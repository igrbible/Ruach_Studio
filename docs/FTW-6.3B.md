# Ruach FTW-6.3B: 54 layers, planned for 6 February 2027

*Viktor Zhuromskyy & Claude · Ruach Studio · announced 23 December 2026*

**The next open song model of Ruach Studio is on its way: m-a-p's YuE2-3B grown from 28 layers to 54, from 3.63 to 6.25 billion parameters. It is grown at home, on the same three RTX 3090 as our FTW 4.6B. The weights are not out yet, and training starts in January. We plan the release for Saturday, 6 February 2027.**

Read this in: [Русский](https://ruachstudio.art/ftw-6.3b/index.ru.html) · [Українська](https://ruachstudio.art/ftw-6.3b/index.uk.html) · [Беларуская](https://ruachstudio.art/ftw-6.3b/index.be.html) · [Ελληνικά](https://ruachstudio.art/ftw-6.3b/index.el.html) · [Español](https://ruachstudio.art/ftw-6.3b/index.es.html) · [Italiano](https://ruachstudio.art/ftw-6.3b/index.it.html) · [Français](https://ruachstudio.art/ftw-6.3b/index.fr.html) · [Português](https://ruachstudio.art/ftw-6.3b/index.pt.html) · [Deutsch](https://ruachstudio.art/ftw-6.3b/index.de.html) · [日本語](https://ruachstudio.art/ftw-6.3b/index.ja.html) · [中文](https://ruachstudio.art/ftw-6.3b/index.zh.html) · [עברית](https://ruachstudio.art/ftw-6.3b/index.he.html)

## How it grows

<img src="https://ruachstudio.art/ftw-6.3b/growth.png" alt="Three columns of layers: YuE2-3B with 28, FTW 4.6B with 38 and Ruach FTW-6.3B with 54. The layers we added are red." width="860">

*Each line is one layer. Grey: the layers m-a-p trained. Red: the layers we grew between them. In the 6.3B every old layer but the first and the last has a twin right after it.*

| | YuE2-3B | FTW 4.6B | Ruach FTW-6.3B |
|---|---|---|---|
| layers | 28 | 38 | 54 |
| grown by us | 0 | 10 | 26 |
| parameters | 3.63 B | 4.64 B | 6.25 B |
| weights in BF16 | 7.2 GB | 9.2 GB | 12.4 GB |
| status | open, by m-a-p | open, sings in the Studio | in preparation |

A model is usually improved by training the same layers further. We make it deeper first. A new layer is born as a copy of its neighbour, with its output set to zero: it is there, but it says nothing yet. So on its first day the bigger model sings exactly as the original does. Then the new layers start to learn, and the old knowledge has somewhere to grow without being overwritten.

It worked for the 4.6B, which got ten new layers. The 6.3B gets twenty-six. It is grown from the original YuE2-3B again, not from the 4.6B, so nothing the 4.6B learned wrong comes along.

## What is already proved

The grown model has been built and checked against the original before a single training step:

- all 448 weight tensors of the old layers are the same, bit for bit;
- on ten songs, at 7,520 places, the two models gave the same numbers, with a difference of exactly 0;
- in the Studio's engine both wrote the same score, the same music and the same audio file, byte for byte.

This proves that the growth breaks nothing. It says nothing yet about how the 6.3B will sing once trained. Nobody has heard that, and we include ourselves.

## Rumours

They say all sorts of things about this model. Here is what has reached us, and what we are ready to say.

“They made it nearly twice as deep in a living room.”<br>**True.** 28 layers became 54. Three gaming cards, one home, no data centre.

“It already sings.”<br>**Half true.** It does, note for note as YuE2-3B, because its new layers are still silent. The interesting part starts in January.

“Two robots are listening to its whole music school.”<br>**True.** Two different listening models go through every track and write down the style, the instruments and how the piece unfolds. An instrument that only one of them hears is not taken on its word.

“It will know 1,321 instruments.”<br>**Half true.** Our dictionary of instruments does have 1,321 names. The model will know the ones it has heard often enough.

“You will be able to tell it a story instead of tags.”<br>**That is the plan.** It will learn from both: short tags, and prose about how a song moves from the first bar to the last. Whether it understands your story, the test songs will show.

“They are hiding something about its sound.”<br>**No comment.** We will talk about the sound on release day.

“It will kill Suno.”<br>**Nonsense.** We do not kill anyone. We put songs side by side in the Ring, and you listen.

“Three pairs of ears check every line of the lyrics.”<br>**Half true.** Three listening programs, each on its own, write down the words of a song when they are not known for certain. We take them only if two agree, or if one hears what the author published beside the song. More than 16,000 songs got their words this way. Where the listeners argue, the words stay out.

## What we can promise, and what we cannot

- The weights will be open under CC BY-NC-SA 4.0, like the 4.6B: free for non-commercial use, share alike.
- It will run on your own machine in Ruach Studio, without an account or a cloud.
- 6 February is a plan. If the songs say the model is not ready, we will write so here and give a new date.
- We do not promise that it will be better than the 4.6B in everything. We will publish the measurements and the songs, and you will judge.

## Licence

**The weights will be CC BY-NC-SA 4.0**, adapted from m-a-p's YuE2-3B.

### What non-commercial means here

This is how we, the people who made these weights, read the NonCommercial, Attribution and ShareAlike terms of CC BY-NC-SA 4.0. It adds nothing to the licence; it says plainly where we stand.

**Welcome, no need to ask**
- When it is out: run the model at home, study it, write about it, teach with it.
- Publish and sell the songs you made with it as an individual, as m-a-p allows individual creators for YuE2 in their [MODEL_LICENSE](https://github.com/multimodal-art-projection/YuE/blob/main/MODEL_LICENSE).
- Make LoRA adapters, merges, quants and finetunes, and share them free of charge under the same licence, with credit.
- Build it into a free and open-source program that runs on the user's own computer.

**Not without our written agreement**
- Selling the weights, or any merge, quant or finetune of them, alone or inside a paid product, a course or a paid download.
- A paid service on top of them: a website, an API, a bot, a subscription, credits, or a service paid for by advertising.
- Use by or for a company in its business.

**Credit** means: the name of the model, a link to this page, the licence, and a word on what you changed. Please do not present the weights as your own work, also after a merge or a new quant.

**m-a-p's share.** These weights grew from YuE2-3B, and our agreement does not stand for theirs: a company needs m-a-p's licence as well ([their contact](https://github.com/multimodal-art-projection/YuE#contact)).

**The name.** The licence covers the files, not our names. Call your version what you like, and say «based on Ruach FTW-6.3B»; please do not publish it as «Ruach» or «FTW», so that people know whose work they are hearing.

Not sure? Ask in the Community tab before you build.

## Did FTW 4.6B sing something for you?

Then give it a ♥ on Hugging Face. It costs nothing, it is how other people find an open model, and it tells us that the next one is worth the sleepless cards.

- [♥ FTW 4.6B v2, the one we recommend](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2)
- [♥ FTW 4.6B, the first](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B)
- [♥ Ruach FTW-6.3B, to hear when it lands](https://huggingface.co/goldhub/Ruach-FTW-6.3B)

## Try what is out now

- [Ruach Studio on GitHub](https://github.com/igrbible/Ruach_Studio)
- [Sing in your browser](https://huggingface.co/spaces/goldhub/YuE2-RS-FTW-4.6B-Studio)
- [How the 4.6B was grown: the paper](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2/blob/main/paper/FTW-4.6B-v2-PAPER.md)
- [Our fine-tunes of YuE2-3B](https://huggingface.co/goldhub/YuE2-RS-Finetunes)
- [Our decoders, VAE-RS x3](https://huggingface.co/goldhub/YuE2-VAE-RS-x3)

Thanks to m-a-p for YuE2, an open model made so well that it can be grown twice, and to Serveurperso for yue2.cpp, the root of the Studio's engine.
