"""HERESY 3150 · SONICS' SpecTTTra classifier, the part that hears (the AI detector, lab/ai_detect.py).

The network of «SONICS: Synthetic Or Not — Identifying Counterfeit Songs» (Md Awsafur Rahman, Zaber Ibn Abdul Hakim, Najibul Haque Sarker,
Bishmoy Paul, Shaikh Anowarul Fattah; ICLR 2025), its code at https://github.com/awsaf49/sonics, commit 9156ffad151f797c71556923c4a02fa01fa8fc91,
under the MIT licence (Copyright (c) 2023 awsaf49; the text in LICENSES/sonics-MIT.txt). Only what inference needs is kept, the classes and their
parameter names as the authors wrote them, so their released weights load unchanged: the mel front end (sonics/layers/feature.py), the positional
encodings (embedding.py), the spectro-temporal tokenizer (tokenizer.py), the transformer (transformer.py, after timm), SpecTTTra
(sonics/models/spectttra.py) and the classifier around it (sonics/models/model.py, hf_model.py). Training's augmentation, the ViT and timm encoders and the
Hub upload are left out. The SONICS dataset (CC BY-NC 4.0 with its own restrictions) is not used here: only the code and the weights, both MIT.

    net = load(folder)        a folder with the authors' config.json and pytorch_model.bin
    logits = net(audio)       audio [B, samples] at 16 kHz, each row divided by its own standard deviation"""
import json
import math
from pathlib import Path
from types import SimpleNamespace

import torch
import torch.nn as nn
import torch.nn.functional as F
from timm.layers import Mlp, use_fused_attn
from torchaudio.transforms import AmplitudeToDB, MelSpectrogram


def _cfg(d):
    """the authors' dict2cfg: one level of namespaces"""
    d = {k: SimpleNamespace(**v) if isinstance(v, dict) else v for k, v in d.items()}
    c = SimpleNamespace(**d)
    c.audio.max_len = int(c.audio.max_time * c.audio.sample_rate)
    return c


class MeanStdNorm(nn.Module):
    def __init__(self, eps=1e-6):
        super().__init__()
        self.eps = eps

    def forward(self, X):
        mean = X.mean((1, 2), keepdim=True)
        std = X.reshape(X.size(0), -1).std(1, keepdim=True).unsqueeze(-1)
        return (X - mean) / (std + self.eps)


class FeatureExtractor(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        m = cfg.melspec
        self.audio2melspec = MelSpectrogram(n_fft=m.n_fft, hop_length=m.hop_length, win_length=m.win_length, n_mels=m.n_mels,
                                            sample_rate=cfg.audio.sample_rate, f_min=m.f_min, f_max=m.f_max, power=m.power)
        self.amplitude_to_db = AmplitudeToDB(top_db=m.top_db)
        if m.norm != "mean_std":                        # every released SpecTTTra says mean_std; another would hear differently
            raise ValueError(f"SONICS: a mel normalisation this copy does not keep ({m.norm})")
        self.normalizer = MeanStdNorm()

    def forward(self, x):
        with torch.autocast(x.device.type, enabled=False):
            return self.normalizer(self.amplitude_to_db(self.audio2melspec(x.float())))


class SinusoidPositionalEncoding(nn.Module):
    def __init__(self, token_dim, max_len=5000):
        super().__init__()
        pe = torch.zeros(max_len, token_dim)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, token_dim, 2).float() * (-torch.log(torch.tensor(10000.0)) / token_dim))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x):
        return x + self.pe[:, : x.size(1), :]


class LearnedPositionalEncoding(nn.Module):
    def __init__(self, token_dim, num_tokens):
        super().__init__()
        self.pe = nn.Parameter(torch.randn(1, num_tokens, token_dim) * 0.02)

    def forward(self, x):
        return x + self.pe


class Tokenizer1D(nn.Module):
    def __init__(self, input_dim, token_dim, clip_size, num_clips, pre_norm=False, pe_learnable=False):
        super().__init__()
        self.conv1d = nn.Conv1d(input_dim, token_dim, clip_size, stride=clip_size, bias=not pre_norm)
        self.act = nn.GELU()
        self.pos_encoder = SinusoidPositionalEncoding(token_dim) if not pe_learnable else LearnedPositionalEncoding(token_dim, num_clips)
        self.norm_pre = nn.LayerNorm(token_dim, eps=1e-6) if pre_norm else nn.Identity()

    def forward(self, x):
        x = self.act(self.conv1d(x)).transpose(1, 2)
        return self.norm_pre(self.pos_encoder(x))


class STTokenizer(nn.Module):
    def __init__(self, input_spec_dim, input_temp_dim, t_clip, f_clip, embed_dim, pre_norm=False, pe_learnable=False):
        super().__init__()
        self.num_temporal_tokens = math.floor((input_temp_dim - t_clip) / t_clip + 1)
        self.num_spectral_tokens = math.floor((input_spec_dim - f_clip) / f_clip + 1)
        self.temporal_tokenizer = Tokenizer1D(input_spec_dim, embed_dim, clip_size=t_clip, num_clips=self.num_temporal_tokens,
                                              pre_norm=pre_norm, pe_learnable=pe_learnable)
        self.spectral_tokenizer = Tokenizer1D(input_temp_dim, embed_dim, clip_size=f_clip, num_clips=self.num_spectral_tokens,
                                              pre_norm=pre_norm, pe_learnable=pe_learnable)

    def forward(self, x):
        return torch.cat((self.temporal_tokenizer(x), self.spectral_tokenizer(x.permute(0, 2, 1))), dim=1)


class Attention(nn.Module):
    def __init__(self, dim, num_heads=8, qkv_bias=False, attn_drop=0.0, proj_drop=0.0):
        super().__init__()
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.scale = self.head_dim ** -0.5
        self.fused_attn = use_fused_attn()
        self.qkv = nn.Linear(dim, dim * 3, bias=qkv_bias)
        self.q_norm = nn.Identity()
        self.k_norm = nn.Identity()
        self.attn_drop = nn.Dropout(attn_drop)
        self.proj = nn.Linear(dim, dim)
        self.proj_drop = nn.Dropout(proj_drop)

    def forward(self, x):
        B, N, C = x.shape
        q, k, v = self.qkv(x).reshape(B, N, 3, self.num_heads, self.head_dim).permute(2, 0, 3, 1, 4).unbind(0)
        if self.fused_attn:
            x = F.scaled_dot_product_attention(q, k, v)
        else:
            x = ((q * self.scale) @ k.transpose(-2, -1)).softmax(dim=-1) @ v
        return self.proj(x.transpose(1, 2).reshape(B, N, C))


class TransformerBlock(nn.Module):
    def __init__(self, dim, num_heads, mlp_ratio=4.0, attn_drop=0.0, proj_drop=0.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.attn = Attention(dim, num_heads=num_heads, attn_drop=attn_drop, proj_drop=proj_drop)
        self.norm2 = nn.LayerNorm(dim)
        self.mlp = Mlp(in_features=dim, hidden_features=int(dim * mlp_ratio), act_layer=nn.GELU, drop=proj_drop)

    def forward(self, x):
        x = x + self.attn(self.norm1(x))
        return x + self.mlp(self.norm2(x))


class Transformer(nn.Module):
    def __init__(self, embed_dim, num_heads, num_layers, mlp_ratio=4.0, attn_drop=0.0, proj_drop=0.0):
        super().__init__()
        self.blocks = nn.ModuleList([TransformerBlock(embed_dim, num_heads, mlp_ratio, attn_drop, proj_drop) for _ in range(num_layers)])

    def forward(self, x):
        for block in self.blocks:
            x = block(x)
        return x


class SpecTTTra(nn.Module):
    def __init__(self, input_spec_dim, input_temp_dim, embed_dim, t_clip, f_clip, num_heads, num_layers, pre_norm=False, pe_learnable=False,
                 pos_drop_rate=0.0, attn_drop_rate=0.0, proj_drop_rate=0.0, mlp_ratio=4.0):
        super().__init__()
        self.embed_dim = embed_dim
        self.st_tokenizer = STTokenizer(input_spec_dim, input_temp_dim, t_clip, f_clip, embed_dim, pre_norm=pre_norm, pe_learnable=pe_learnable)
        self.pos_drop = nn.Dropout(p=pos_drop_rate)
        self.transformer = Transformer(embed_dim, num_heads, num_layers, attn_drop=attn_drop_rate, proj_drop=proj_drop_rate, mlp_ratio=mlp_ratio)

    def forward(self, x):
        if x.dim() == 4:
            x = x.squeeze(1)
        return self.transformer(self.pos_drop(self.st_tokenizer(x)))


class Classifier(nn.Module):
    """the authors' AudioClassifier for SpecTTTra, in inference: the mel, the bilinear resize to the input shape, the encoder, the mean of
    its tokens, one logit (P(synthetic) after a sigmoid)"""

    def __init__(self, cfg):
        super().__init__()
        m = cfg.model
        if m.name != "SpecTTTra":
            raise ValueError(f"SONICS: only SpecTTTra is kept here, not {m.name}")
        self.input_shape = tuple(m.input_shape)
        self.seconds = float(cfg.audio.max_time)
        self.rate = int(cfg.audio.sample_rate)
        self.ft_extractor = FeatureExtractor(cfg)
        self.encoder = SpecTTTra(input_spec_dim=m.input_shape[0], input_temp_dim=m.input_shape[1], embed_dim=m.embed_dim, t_clip=m.t_clip,
                                 f_clip=m.f_clip, num_heads=m.num_heads, num_layers=m.num_layers, pre_norm=m.pre_norm, pe_learnable=m.pe_learnable,
                                 pos_drop_rate=getattr(m, "pos_drop_rate", 0.0), attn_drop_rate=getattr(m, "attn_drop_rate", 0.0),
                                 proj_drop_rate=getattr(m, "proj_drop_rate", 0.0), mlp_ratio=getattr(m, "mlp_ratio", 4.0))
        self.classifier = nn.Linear(m.embed_dim, cfg.num_classes)

    def forward(self, audio):
        spec = F.interpolate(self.ft_extractor(audio).unsqueeze(1), size=self.input_shape, mode="bilinear")
        return self.classifier(self.encoder(spec).mean(dim=1))


def load(folder, device="cpu"):
    """The authors' config.json and pytorch_model.bin from a folder. Every weight of the network must be in the file: the authors load with
    strict=False (their training's augmentation has no weights to miss), so a key that does not land is said here, never passed over."""
    folder = Path(folder)
    cfg = _cfg(json.loads((folder / "config.json").read_text(encoding="utf-8")))
    net = Classifier(cfg)
    state = torch.load(folder / "pytorch_model.bin", map_location="cpu", weights_only=True)
    state = {k: v for k, v in state.items() if not k.startswith("augment.")}
    got = net.load_state_dict(state, strict=False)
    lost = [k for k in got.missing_keys if not k.endswith(("mel_scale.fb", "spectrogram.window"))]   # the mel front end's buffers, made, not learned
    if lost or got.unexpected_keys:
        raise RuntimeError(f"SONICS weights in {folder.name} do not fit: missing {lost[:4]}, unexpected {got.unexpected_keys[:4]}")
    return net.eval().to(device)
