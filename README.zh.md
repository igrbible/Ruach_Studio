<p align="right"><a href="README.md">English</a> · <a href="README.ru.md">Русский</a> · <b>简体中文</b></p>

# Ruach Studio · YuE2 音乐工作室

**一款免费、开源、本地的 AI 音乐生成器（SUNO 的开放替代方案）：写下歌词和风格，工作室就在你自己的显卡上作曲、演唱，直接生成整首歌。** 无需订阅，不扣点数，作品只留在你自己的电脑上。

<p align="center">
  <a href="https://github.com/igrbible/Ruach_Studio/releases/download/v2.2.4/RuachStudio-2.2.4-windows-x64-beta.zip"><img src="docs/readme/download-windows.svg" alt="下载 Windows 11 版（测试版，1.3 GB）" height="52"></a>
  <a href="https://github.com/igrbible/Ruach_Studio/releases/download/v2.2.4/RuachStudio-2.2.4-core-x86_64.AppImage"><img src="docs/readme/download-linux.svg" alt="下载 Linux 版（AppImage，1.3 GB）" height="52"></a>
  <a href="https://github.com/igrbible/Ruach_Studio/releases/download/v2.2.4/RuachStudio-2.2.4-macos-arm64-beta.zip"><img src="docs/readme/download-mac.svg" alt="下载 Apple Silicon 的 Mac 版（实验版，181 MB）" height="52"></a>
</p>

- **Windows 11**，测试版，1.3 GB：解压 zip 并启动 `RuachStudio.exe`；程序没有数字签名，Windows 会弹出提示（[怎么处理](#windows-and-macos-native-beta)）。
- **Linux**，1.3 GB：AppImage，只有一个文件，直接运行（[怎么用](#linux-appimage)）。要用全部房间（包括训练室），请看 [INSTALL.md](INSTALL.md)。
- **Apple Silicon 的 Mac**，实验版，181 MB：还没有人告诉我们用它唱出过一整首歌，另有一份“只听到噪声”的报告[尚未解决](https://github.com/igrbible/Ruach_Studio/issues/41)（[怎么用](#windows-and-macos-native-beta)）。

**最低显卡要求**：6 GB 显存的 NVIDIA 显卡能唱短歌，8 GB 能唱一般长度的歌，24 GB 能用所有房间。小显存的数字是我们在大显存的显卡上推算的：如果你用的正是这样的卡，欢迎[告诉我们实际情况](https://github.com/igrbible/Ruach_Studio/discussions)。AMD 和 Intel 是测试版（[详情](#requirements)）。首次启动会问你：**马上唱歌**（Sing now），下载 6 GB 模型；还是**全部**（Everything），下载 13 GB（24 GB 卡为 16 GB）；在 Windows 上还会下载几 GB 的 Python 包。

**▶ 听一首它唱的歌**：[Wind Inside the Stone](https://ruachstudio.art/dozen/02-1.mp3)，一首强力抒情曲（power ballad），3:06。[全部十二首](https://ruachstudio.art/zh/#dozen) · [四十首与 SUNO、Musicful 的并排对比](https://ruachstudio.art/zh/#ring)。

**🎬 影片：一刻钟看懂、听懂我们的模型。** YuE2-RS-FTW-4.6B v2 是什么，它在哪台家用服务器上学会唱歌，同一首歌由 SUNO、Musicful、ACE Music、MiniMax 和 ACE-Step 演唱的样子，一首完整的歌，再经过电子管压缩器的同一首歌，测量结果，以及模型还做不到的事。有[英语](https://youtu.be/rnWueGdv5bg)和[俄语](https://youtu.be/BnugTA22ooo)版，每部都带十三种语言的字幕；其他语言即将推出。

<p align="center">
  <a href="https://youtu.be/rnWueGdv5bg"><img src="docs/readme/film-ftw46-en.jpg" alt="英语影片" width="32%"></a>
  <a href="https://youtu.be/BnugTA22ooo"><img src="docs/readme/film-ftw46-ru.jpg" alt="俄语影片" width="32%"></a>
</p>

**📻 我们自己的电台正在播出：[radio.ruachstudio.art](https://radio.ruachstudio.art/)。** 两个频道：我们的歌曲，以及 FTW 4.6B 的试作（有词与无词），全部由本工作室制作，并由其中的“广播台”房间从我们家里播出（[方法](docs/RADIO.md)）。每首歌下方都写明所用的模型、解码器和采样器。

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-create-night.png"><img src="docs/guide/studio-create.png" alt="Ruach Studio：歌曲及其歌词，画布上有你正在听的录音，以及所有录音" width="100%"></picture>
</p>

**一站式 Ruach Studio · 终极 YuE2 工作室 · 全功能音乐制作套件 · 部署在你本地的多 GPU 主力机**，由我们自己的模型 [YuE2-RS-FTW-4.6B](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2) 驱动。发布版的每个文件及其校验和：[最新发布](https://github.com/igrbible/Ruach_Studio/releases/latest)。

<p align="center"><img src="src/brand/ruach-banner.png" alt="Ruach Studio · OSEM: Open Source, Engaged &amp; Musical" width="860"></p>

<p align="center"><b>OSEM</b> <i>（读作 awesome）</i> · Open Source, Engaged &amp; Musical</p>

<p align="center"><a href="https://ruachstudio.art/zh/">官网</a> · <a href="https://github.com/igrbible/Ruach_Studio">GitHub</a> · <a href="https://huggingface.co/goldhub/Ruach_Studio_Models_v2">Hugging Face 上的模型</a> · <a href="https://github.com/igrbible/Awesome-YUE2">Awesome YUE2</a> · <a href="docs/GUIDE.zh.md">指南</a> · <a href="DONATE.md">支持工作室</a></p>

> Ruach Studio 是在你自己的硬件上运行的开放音乐生成：模型、乐谱、适配器和每一条录音都属于你，没有什么要按 token 付租金。开放模型如今已经足够好，能够独当一面；缺的是围绕它们的工作室：这正是我们在做的，而且全程公开。音乐应当可以自由地创作、自由地分享：没有嗓音、没有乐器、也没有录音室的人，同样有权把自己的思想和感受托付给声音。

> **⚠ 不能用免费的云端 GPU。** Ruach Studio 无法在 Google Colab、Kaggle 或任何免费的 notebook GPU 上运行，所以别在那儿浪费一个晚上：它是一整个工作室，不是一个 notebook。它在所在的机器上编译自己的 C++/CUDA 引擎，旁边一直运行着一个服务器和一组 Python 服务，安装需 30.4 到 33.7 GB 磁盘（若安装所有房间则需 131.2 到 249.0 GB）。免费会话的显卡、内存、会被清空的磁盘和几小时的时限都撑不住。它需要你自己的电脑（Windows 11、Linux、Mac 实验版），或你租下并长期保留的服务器，最好配一块 NVIDIA 显卡：全部功能 24 GB，只唱歌、用较小的模型副本则 8 GB 或更多。

> **⚠ 屏幕。** 工作室的设计会适应窗口，但一切都有极限。它是为 **1920×1080、100 % 缩放** 的浏览器窗口而制作的；理想的显示器是 **2K（2560×1440），22″ 或更大，16:9 或更宽**。

**在你自己的机器上，由文字生成歌曲。** 围绕开放歌曲模型 **YuE2** 的完整工作室：写下风格和歌词，工作室就在你自己的 GPU 上作曲、演唱并渲染歌曲。你的歌曲、文字和设置永远不会离开它：写作室只有在你把它指向那里时才会使用云端聊天模型，调试日志只有在你发送并确认后才会出去，页面本身不从互联网加载任何内容（见 [依赖项](#dependencies)）；lab 服务每周询问 GitHub 是否有新版本发布，除非 引擎 → 更新 另有说明。

如果你在找 **YuE2 WebUI** 或 **YuE studio**：这就是，而且它已经长成了一整套音乐工作站。它通过 yue2.cpp 在你自己的 NVIDIA GPU 上运行 YuE2，即 YuE（m-a-p 的开放歌曲模型）的继任者。

> ### <a id="featureset"></a>**功能集**
> - **八个房间同在一个页面**：音乐人做出歌曲，写作室写歌，精修室完成它，画室为它绘画，影像室为它拍片，朗读把你的文本读出声来，资料馆收藏每一段录音，训练室把你的歌教给模型。
> - **完整的歌曲**，最长八分钟：用 YuE2-RS-FTW-4.6B v2，一首四分钟的歌（先写乐谱）在一张 RTX 3090 上约需三分半钟，在一张 Intel Arc Pro B50（测试版）上约需九分钟；见 [实测](#measured)。
> - **先有乐谱，并且由你编辑**：第一个音响起之前，YuE2 就已用 ABC 写好旋律与和弦；你可以在钢琴卷帘中修改、移调，导入自己的乐谱或 MIDI，让模型从你写的几小节接着写，也可以铺一层和弦让它在上面演唱。*和弦*（关 · 轻柔 · 多样 · 大胆）让和声不致整首歌只循环一个和弦进行。
> - **歌曲随写随编**：替换某一段而听不出接缝、延长录音、两项引导（风格的牵引力与歌词的约束力）、两个由你保留的种子（音乐的和声音的）。
> - **我们自己的模型**：**YuE2-RS-FTW-4.6B v2**，工作室自 2.2.0 起的默认模型：m-a-p 的 YuE2-3B 由我们从 28 层扩展到 38 层，再用音乐继续训练，并靠耳朵挑选（[其仓库](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2)、[其页面](https://ftw.ruachstudio.art)、[Hugging Face Spaces 上的工作室](https://huggingface.co/spaces/goldhub/YuE2-RS-FTW-4.6B-Studio) 可在浏览器中试用）；v1，2.1 的默认模型，保有[自己的仓库](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B)。我们对 3B 的微调模型也在旁边，海啸波（Tsunami Wave，RS-TW 2.0，用 109,250 首曲目、约 6,650 小时训练）和第一波（First Wave），训练时用过的每一个词都已公开。所有模型都在[擂台](#the-ring-yue2-against-suno-v6-and-musicful)中与 SUNO v6 和 Musicful V3 对比测量。我们自己的解码器：**YuE2-VAE-RS x3 v2**，每个安装都自带，歌曲由它解码；旁边还有 x3 v1、v3.1 和 v3.2，以及供 NVIDIA 显卡选用的 **256 链**（U1 提升潜变量，D256 解码，0.85 GB）；保留潜变量的录音可以用其中任何一个再次解码（[权重](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS)、[研究](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-study.html) 和 [程序员指南](https://huggingface.co/goldhub/YuE2-RS-Finetunes/blob/main/docs/VAE-RS-x3-integration.md)）。
> - **下一个：Ruach FTW-6.3B**，同一个 YuE2-3B 扩展到 54 层，计划于 2027 年 2 月 6 日（星期六）发布；目前还没有权重：[已经证实的、计划中的，以及传闻](docs/FTW-6.3B.md)。
> - **如何为我们的模型署名**：`YuE2-RS-FTW-4.6B v2 by Ruach Studio (Viktor Zhuromskyy & Claude), based on YuE2-3B by m-a-p · CC BY-NC-SA 4.0`。这是我们自己的模型，并非 m-a-p 官方版本；在视频、软件或节点包中使用时，请复制这一行并附上[模型链接](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2)。
> - **独立项目**：Ruach Studio 与 [m-a-p](https://huggingface.co/m-a-p) 没有任何隶属关系，也未获其背书。我们的微调模型和加深模型以 m-a-p 公开发布的权重为基础，我们之间的联系仅此而已。
> - **每个峰值都完整**：输出端没有削波器，长长的余音和安静的部分都原样保留。
> - **精修室**：画布上有三十多个节点，类似 ComfyUI：分轨（BS-Roformer、htdemucs）、去嗡声、按响度目标做母带处理、超分（UniverSR、Apollo-vocal）、声音转 MIDI（MuScriptor、Basic Pitch）、按录音自身乐谱演奏的 MIDI 管弦乐（SFZ，若你有 Pianoteq 也可）、铺在歌曲下方的自然声、Whisper 歌词检查；还有一个 DAW，含各轨道、EQ、噪声门、压缩器、发送、自动化以及音频编辑器的剪切和淡入淡出。
> - **你自己的乐器**：音库构建器（Bank Builder）把一种乐器（杜杜克、羊角号）的录音做成音准校好、可循环的 SFZ 音库，供 DAW 使用。
> - **画室与影像室**：根据你的文字生成封面、16:9 和 9:16 图片（Qwen-Image 2512 配合 Lightning，SeedVR2 用于超分）；规划音乐视频，围绕一个主角绘制关键帧，动态镜头（MiniMax H3），按节拍剪辑，拥有自己的风格（3D LUT、颗粒、暗角）。
> - **朗读**：你的文本由 Fish Audio 的 Drama 3 通过 audio.cpp 朗读，支持十二种语言，可使用引擎自己的声音、十二种内置声音之一、根据描述构建的声音，或从一小段音频构建的你自己的声音（仅在声音所有者同意的情况下克隆），可作为旁白或每个说话者各有声音的对话，带有情感标签和你自己的重音词典；自带乌克兰语（lang-uk 的词典）、俄语（A. A. Zaliznyak 的词典）和白俄罗斯语（GrammarDB）的重音，数字按句子所需的格用文字读出，并且可为任何其他语言接入你自己的大词典；Whisper 会把每段文本读回并标记丢失或增加的词；量化版本根据你显卡的空闲显存选择，并且它也能在 Intel Arc 或处理器上朗读。Built with Fish Audio。
> - **在你自己的歌曲上训练 LoRA**，在工作室里，不量化（bf16），在多张卡上，遥测会告诉你先听哪些轮次。适配器按实测过的强度叠加，不越过实测的上限，每个都有自己贯穿全曲的强度曲线。
> - **每段录音都有人照管的资料馆**：工作区、十六种反应、笔记、锁定和可恢复的回收站；每段录音的谱系树；用于公正试听的盲听集；在一个比较窗口中最多二十四个版本，按它们自己的声音同步；每次下载都签入 Content Credentials（C2PA）。
> - **防止垃圾输出的守卫**：损坏的乐谱在几秒内被捕获并停止运行，不让 GPU 白跑一分钟；失败就明说失败，绝不装作已经完成。
> - **送进你的 DAW**（测试版）：一个 REAPER 工程或 DAWproject，含分轨、MIDI 乐谱、速度、段落和你的标记作为区域，以及时间线上的歌词。
> - **脚本和智能体**：一个 API（OpenAPI 3.1）和一个 MCP 服务器，用于 Claude Code、Claude Desktop 或任何 MCP 客户端（[docs/MCP.md](docs/MCP.md)），在你的机器和网络上。
> - **你的语言**：整个页面提供英语、俄语、乌克兰语、白俄罗斯语、希腊语、西班牙语、意大利语、法语、葡萄牙语、德语、日语、中文和希伯来语（从右到左），在顶栏点一下即可切换，标志上的文字也随之改变。
> - **多张 GPU，多项任务**：一张卡合成，其他卡训练或朗读；工作室可通过 https 安装为应用，也能在手机上播放。
>
> ### <a id="why-ruach-studio-beats-suno-and-where-it-does-not-yet"></a>**Ruach Studio 哪里胜过 SUNO，哪里（暂时）还没有**
>
> Ruach Studio 2.2 与我们的 YuE2-RS-FTW-4.6B v2 对阵 SUNO，逐房间比较。
>
> | | Ruach Studio 2.2 · YuE2-RS-FTW-4.6B v2 | SUNO |
> |---|---|---|
> | **模型** | YuE2-RS-FTW-4.6B v2，我们的，权重开放，可下载并保留；旁边还有 m-a-p 的 YuE2-3B、我们的微调和你自己的 LoRA，逐歌选择 | 他们的，从他们的列表中选择，永远不会在你的磁盘上 |
> | **在擂台上** | Whisper 歌词错误率，混音上 21.8%，分离出的人声上 26.7%；安静处的沙声 -15.6 dB；解码器 25 Hz 嗡声 0.9 dB（二十张曲目卡，每张两个种子，[擂台](#the-ring-yue2-against-suno-v6-and-musicful)）| 23.1% 和 27.4%；-15.7 dB；0.1 dB（按其服务交付，已母带处理）|
> | 运行位置 | 你的 GPU，或多张；你的歌永远不会离开它 | 他们的云 |
> | 成本 | 电费 | 订阅和点数 |
> | **音乐人** · 乐谱 | 先写出来，看得见，改得了，归你所有（ABC、MIDI）；也可以导入自己的乐谱或 MIDI，或铺一层和弦让它唱 | 隐藏 |
> | **音乐人** · 歌词 | 每行旁边的计拍条：拍数对照段落的标尺，音节按每种语言的规则；当你输入 «[» 时提供段落标签 | 一个文本框 |
> | **音乐人** · 录音，重来与改动 | 从你保留的两个种子精确重现；替换段落而接缝听不出，扩展、裁剪、移除、编排，其速度在乐谱的小节线上改变 | 扩展、替换段落、裁剪：在云端 |
> | **写作室** | 歌曲作为带版本和文本配置的文档；一个聊天模型与你一起起草和修改，Qwopus3.5-9B 在你自己的卡上，只有当你指向云端时才使用云端模型 | 根据请求为你写歌词 |
> | **精修室** | 画布上三十多个节点：分轨（BS-Roformer、htdemucs）、去嗡声、按响度目标做母带处理、超分（UniverSR、Apollo-vocal）、声音转 MIDI、按录音自己的乐谱演奏的 MIDI 管弦乐、Whisper 歌词检查、从低音里读出的帧率嗡声；前后对比测量每一步改变了什么 | 分轨，在云端 |
> | **DAW**（测试版）| 在精修室中：轨道，每轨一个版本，均衡器、噪声门、压缩器、发送、总线、自动化、带淡入淡出的剪切；输出到 REAPER 或 DAWproject，含乐谱、段落和歌词（测试版）| 他们自己的浏览器内 DAW，在最高档套餐中 |
> | **朗读** | 你的文字以十二种语言朗读，作为旁白或对话：十二种内置声音、根据描述的声音，或从一小段录音得来的你自己的声音（经所有者同意）；Whisper 回听每一段 | 无 |
> | **画室**（测试版）| 封面、16:9 和 9:16 来自你的文字（Qwen-Image 2512），在你的卡上 | 每首歌制作一个封面 |
> | **影像室**（测试版）| 一个音乐视频：镜头在唱词处剪切，关键帧由画室制作，动态镜头由 MiniMax H3 制作，有时间线和自己的外观 | 一个可分享的短视频 |
> | **LoRA 训练室** | 一个用你自己的歌训练出的适配器，不量化，可用多张显卡，其遥测会指出应最先听的轮次 | 无训练 |
> | **资料馆** | 保存每次录音：工作区、反应、笔记、锁定、谱系树、盲听集，最多二十四个版本可按听感和测量比较；每次下载都签入 Content Credentials（C2PA） | 你的歌在他们的云端 |
> | 看见声音 | 播放器上方显示整段录音的频谱图，与波形同步：段落、明亮度与响度、指针处的频谱和音符 | 一条波形 |
> | 脚本和智能体 | 一个 API（OpenAPI 3.1）和一个 MCP 服务器，在你的机器和网络上 | 没有公开 API；有一个企业 API，卖给 Musicful 等经销商 |
> | 代码 | 开放，每处改动都有记录 | 封闭 |
> | **开箱即用的成品感** | **较少**：混音可能有嗡声（去嗡声有帮助），歌词可能偏离（歌词检查会找到位置），有些乐器 YuE2 演奏得单薄，或者根本不会（LoRA 能教会它） | **更多** |
> | **你需要什么** | **NVIDIA 显卡（全精度运行全部需 24 GB），Linux（Windows 11 为测试版，Apple Silicon 的 Mac 为实验版），安装需 30.4 到 33.7 GB 磁盘，装齐所有房间需 131.2 到 249.0 GB（[下载内容](#what-it-downloads)）** | 浏览器 |
> | **歌曲的许可证** | m-a-p 的 YuE2 权重采用 CC BY-NC 4.0，我们的（YuE2-RS-FTW-4.6B、RS 微调）采用 CC BY-NC-SA 4.0，两者均带有个人创作者许可（M-A-P，2026 年 9 月 16 日，我们的模型也保留此许可）：音乐人、创作者或自行行动的个人用户可以免费发布、出售和授权歌曲；公司需要获得作者授权（[MODEL_LICENSE](https://github.com/multimodal-art-projection/YuE/blob/main/MODEL_LICENSE)，[商业使用](#commercial-use)） | SUNO 按套餐的条款 |
>
> 每周都有视频说某个模型 *干掉了* SUNO。这不是一个模型：而是围绕它的工作站，从里到外都是开放的。

模型周围是一整套工作室，共八个房间：**音乐人**做出歌曲，**写作室**与聊天模型一起写歌，**精修室**完成它，**画室**为它画图，**影像室**制作音乐视频，**朗读**把文本读出声来，**资料馆**保存每一次录音，**LoRA 训练室**用自己的训练器把你自己的歌教给 YuE2。

**完整的指南按房间划分，就在工作室里**（按 F1，或栏中 ☰ 里的 **Guide**），也可在这里找到：[docs/GUIDE.zh.md](docs/GUIDE.zh.md)。画室的详细指南：[docs/ARTIST.zh.md](docs/ARTIST.zh.md)，旁边还有工作室其他语言的版本。自己的电台：[docs/RADIO.md](docs/RADIO.md)。通过 MCP 的智能体（Claude Code、Claude Desktop）：[docs/MCP.md](docs/MCP.md)。

## <a id="what-it-downloads"></a>它下载什么

按工作室各 Hugging Face 仓库的固定清单（2026 年 11 月 12 日；解码器 2026 年 12 月 26 日）和全新安装磁盘上的程序及其 Python（2026 年 11 月 1 日；1 GB = 10⁹ 字节）逐文件测量。模型在磁盘上占用的空间就是它下载的内容。首次启动会询问：*Sing now* 带来一首歌所需的部分，*Everything* 带来完整的 YuE2，让音乐人房间的功能立刻全部可用；以下按 *Everything* 计算：程序、其 Python、我们的模型 YuE2-RS-FTW-4.6B（Q8_0，自 2.1.0 起工作室的默认主干）和 m-a-p 的原版主干（按显卡量化）、两个解码器，以及用于翻唱、带 Refined 模式的转录器（2.0.7 到 2.0.10 只带来一首歌所需的部分）。其他所有内容只有在你要求时才会下载：音乐人的其他部件来自 **引擎 → 模型与 LoRA**，每个都标有大小；其他每个房间来自 **引擎 → 模型与 LoRA → 按房间**（它先测量可用空间，只下载能放下并留出 2 GB 余量的内容），或在终端中运行 `launcher/extras.sh`。各部分的大小由显卡决定，安装时也是如此。

| | 是什么 | 24 GB 显卡 | 12–16 GB 显卡 | 8 GB 显卡 |
|---|---|---:|---:|---:|
| 程序 | 工作室的代码（下载 0.2 GB）及其在此构建的引擎 | 0.9 GB | 0.9 GB | 0.9 GB |
| 它的两个 Python | `.venv` 和 `.venv-art`，每个都装有面向 CUDA 12.8 的 PyTorch（下载 8.7 GB） | 16.5 GB | 16.5 GB | 16.5 GB |
| 我们的模型 | YuE2-RS-FTW-4.6B v2，自 2.2.0 起工作室的默认主干（2.1.0 起为 v1）：在 m-a-p 的 YuE2-3B 基础上从 28 层扩展到 38 层并进一步训练，来自其自己的仓库 | 4.9 GB（Q8_0） | 4.9 GB（Q8_0） | 4.9 GB（Q8_0） |
| m-a-p 的主干 | m-a-p 制作的 YuE2-3B，与我们的并列，按显卡量化 | 7.2 GB（BF16） | 3.8 GB（Q8_0） | 3.8 GB（Q8_0） |
| 解码器 | m-a-p 的 Standard（也能编码录音）和我们的 YuE2-VAE-RS x3 v2（float32） | 1.3 GB | 1.3 GB | 1.3 GB |
| 转录器 | SheetSage2 与 MERT-v2-FullSong（float32），用于翻唱、伴奏的乐谱、资料馆的谱子和训练室的素材集，以及其 Refined 模式，即 anime-song 的 SheetSage2-Refined（F16） | 2.9 GB | 2.9 GB | 2.9 GB |
| **安装** | | **33.7 GB** | **30.4 GB** | **30.4 GB** |
| + 音乐人的部件 | 我们的其他解码器（YuE2-VAE-RS x3 v1、v3.1 和 v3.2，每个 0.8 GB；供 NVIDIA 显卡选用的 256 链，0.85 GB）、Whisper、分轨模型、UniverSR 和 Apollo-vocal、LoRA | 10.3 GB | 10.3 GB | 10.3 GB |
| + 写作室 | 通过 llama.cpp 运行的 Qwopus3.5-9B，在此构建（0.75 GB） | 7.4 GB | 7.4 GB | 6.2 GB（紧凑） |
| + 精修室 | MuScriptor large（音频转 MIDI）、FlashSR（声音超分所用；否则在首次使用时下载） | 6.1 GB | 6.1 GB | 6.1 GB |
| + 朗读 | Fish Audio Drama 3、乌克兰语、俄语和白俄罗斯语的重音词典、在此构建的 audio.cpp（1.0 GB） | 42.1 GB（Q8_0） | 26.0 GB（Q4_K） | 26.0 GB（Q4_K，部分从 RAM） |
| + 画室 | 封面所需的辅助模型、Qwen-Image 2512 配 Lightning | 42.9 GB（Q6） | 39.3 GB（Q4） | 39.3 GB（Q4，从 RAM） |
| + 影像室 | MiniMax H3 int8、SeedVR2 7B sharp | 86.3 GB | 需要 24 GB | 需要 24 GB |
| + LoRA 训练室 | 其基座与 MERT-v2-FullSong、风格聆听者 | 20.2 GB | 16.3 GB | 12.9 GB |
| **每个房间** | | **249.0 GB** | **135.9 GB** | **131.2 GB** |

低于 7 GB 的显卡使用 Q6_K（安装的模型 10.9 GB，4.6B 为 Q6_K），或者，低于 4.5 GB 时，只用 m-a-p 自己的主干模型 Q5_K_M（6.9 GB），因为 4.6B 没有比 Q6_K 更小的版本：只能唱短歌。

**仅在点名要求时下载：** 4.6B 的 BF16（9.2 GB）或 Q6_K（3.8 GB），与安装的 Q8_0 并列（引擎 → 模型与 LoRA → YuE2-RS-FTW-4.6B）；m-a-p 的主干模型在这些之外的另一个量化版本（BF16 7.2、Q8_0 3.8、Q6_K 2.9、Q5_K_M 2.6 GB）；其余所有声音引擎：IRA、五个 IRAE、七个 RS-FW 合并模型（其中 RS-FW 2.4 ×0.75，2.0.6 之前的默认）和两个 RS-TW 2.0（×0.75 为 2.0.6 至 2.1.0 的默认，以及 ×0.9）（按房间 → 声音引擎：BF16 107.5 GB、Q8_0 57.1 GB、Q6_K 44.1 GB；每个也可单独在引擎 → 模型与 LoRA 中，7.2、3.8 或 2.9 GB）；画室的十个共享适配器（7.5 GB）、Qwen-Image 2512 的每个 fp8 微调模型（20.4 GB）、Qwen 研究许可下的 Qwen-Image 2.1（33.1 GB）；MiniMax H3 的全部 int8 层级（201 GB）或其 BF16（478 GB）、SeedVR2 3B（7.3 GB）或全部三个（40.2 GB）；bf16 的风格聆听者（22 GB）；MuScriptor small 或 medium（0.2 或 0.6 GB）；资料馆的 💎 工作区（5.6 GB，全部七个）。

**不计入：** NVIDIA 驱动与 CUDA toolkit 12.8（系统自带）、Pianoteq、Organteq 与 Airteq（Modartt 出品，如需请自行购买或试用），以及你的录音。pip 不保留已获取的 wheel 副本（自 2.0.5 起；此前 `~/.cache/pip` 额外保留 8.7 GB）。

## <a id="the-rooms"></a>房间

<table>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-create-night.png"><img src="docs/guide/studio-create.png" alt="音乐人"></picture><br><sub><b>音乐人</b>：风格、歌词、规划模式、VAE、LoRA 的强度条由绿到红，每个都有自己的强度曲线；录音附带它的乐谱、种子以及重做它所需的一切</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-reader-night.png"><img src="docs/guide/studio-reader.png" alt="朗读"></picture><br><sub><b>朗读</b>：在你自己的 GPU 上把文本读出声来，一章、一本书、一部广播剧或一期播客，用一个平稳的声音或以对话的方式，十二种语言；Fish Audio Drama 3 朗读，Whisper 听每一段，读错的会重读（built with Fish Audio）</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-writer-night.png"><img src="docs/guide/studio-writer.png" alt="写作室"></picture><br><sub><b>写作室</b>：把歌曲当作带版本的文档，文本配置，以及与你一起起草和修改的聊天模型</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-post-night.png"><img src="docs/guide/studio-post.png" alt="精修室"></picture><br><sub><b>精修室</b>：频谱、伪影、去嗡声、Whisper 歌词检查、分轨、母带处理、超分；一条链一次运行全部</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-artist-night.png"><img src="docs/guide/studio-artist.png" alt="画室"></picture><br><sub><b>画室</b>：用你自己的提示词为歌曲作画，正方、横幅和竖幅出自同一个种子；画面在舞台上逐渐显现，正方的那张成为录音的封面（测试版）</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-video-night.png"><img src="docs/guide/studio-video.png" alt="影像室"></picture><br><sub><b>影像室</b>（测试版）：为录音制作音乐视频，按演唱的歌词行把歌曲切成镜头，场景与写作室一起写，关键帧由画室绘制，动态镜头由 MiniMax H3 生成；可剪辑的时间线、风格、动画样片和成片</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-collection-night.png"><img src="docs/guide/studio-collection.png" alt="资料馆"></picture><br><sub><b>资料馆</b>：工作区中的每个录音，可搜索、点赞、备注、锁定、导出；标题统计当前打开的收藏夹所含内容</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-train-night.png"><img src="docs/guide/studio-train.png" alt="LoRA 训练室"></picture><br><sub><b>LoRA 训练室</b>：从你自己的歌曲训练适配器：素材集、训练、两部分的曲线讲解、最值得先听的轮次</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-post-canvas-night.png"><img src="docs/guide/studio-post-canvas.png" alt="精修室画布"></picture><br><sub><b>精修室画布</b>：每一步是一个节点，按声音的流向连线，如同 ComfyUI；流水线的路径横贯其上，可运行至任意节点、旁路、克隆、配置文件</sub></td>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-daw-night.png"><img src="docs/guide/studio-daw.png" alt="DAW"></picture><br><sub><b>DAW</b>（测试版，在精修室中）：录音的分轨在控制台的轨道上：每条轨道一个版本，电平、声像、发送、总线和 VCA，自动化，带淡入淡出的剪切，主链；<b>混音</b>渲染你所听到的</sub></td>
  </tr>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/guide/studio-engine-night.png"><img src="docs/guide/studio-engine.png" alt="引擎"></picture><br><sub><b>引擎</b>：模型、内存、哪张卡做什么、解码器、适配器、写作模型、外观、日志、调试日志（默认关闭，除非你选择开启）</sub></td>
  </tr>
</table>

### <a id="day-and-night"></a>日与夜

工作室有 22 个主题，为长时间使用而设计：清晰、安静、连看几个小时也舒服。同一段录音在白天和黑夜：

<table>
  <tr>
    <td width="50%"><img src="docs/guide/studio-create.png" alt="白天的音乐人"><br><sub><b>Scroll &amp; Brick</b>，白天主题</sub></td>
    <td width="50%"><img src="docs/guide/studio-create-night.png" alt="夜晚的音乐人"><br><sub><b>Scroll by Lamplight</b>，夜晚主题</sub></td>
  </tr>
</table>

## <a id="what-makes-it-a-studio"></a>什么让它成为一个工作室

- **防止垃圾输出的守卫。** 当音乐部分写出损坏的乐谱时（推得太猛的适配器会这样），引擎会在据此生成任何音乐之前，几秒内就停下来，并说明原因：哪些适配器、超出极限多少、写出了什么。强度都有实测过的范围；叠加的适配器共用一个实测的上限。

  <img src="docs/guide/babel.png" alt="乐谱中的巴别塔" width="420">
- **自己的 LoRA 训练器。** 工作室在未量化的 bf16 权重上自己训练适配器，并自己制作潜变量缓存。在同一素材集上与 Ostris 的 AI-Toolkit 对比，音乐部分的损失每一轮都在 0.015 以内一致。运行的遥测数据解释了两条曲线，并标出最值得先听的轮次。**你自己的声音也在这里训练**：用你独唱的录音（或其人声分轨）组成素材集，适配器就会用这个声音演唱你的歌曲。在 Linux 上需要 NVIDIA 显卡：YuE2 3B 需 16 GB，默认的 YuE2-RS-FTW-4.6B 需 24 GB（数据见[指南](docs/GUIDE.zh.md)）。

  <img src="docs/guide/train-epochs.png" alt="最值得先听的轮次" width="100%">
- **合拍的歌词。** 每行旁边是它的拍数，对照其段落的标尺：主歌和桥段为一组，预副歌和副歌各自一组；段落中的停顿或间奏不会开启新的一组。音节按各语言自己的规则计算（英语、俄语、乌克兰语、白俄罗斯语、希腊语、西班牙语、意大利语；希伯来语按元音点；中文、日文和韩文按字符），自成一拍的辅音也算。在一行的开头输入 «[»，会提示段落标签，就像代码编辑器提示单词一样；放错的重音符号会被找出；Ctrl+F 仅在文本框内查找。

  <img src="docs/guide/lyrics-meter.png" alt="歌词编辑器：每行的拍数对照其段落的标尺" width="100%">
- **多张 GPU，多项任务。** 在有多张 GPU 的机器上，每张卡各司其职：一张卡合成，其他卡训练，聆听者、Whisper 和分轨则用有空余的卡。只有一张卡时，训练运行时合成会等待，页面会显示这一信息。
- **YuE2 真正会演奏的乐器。** 200 件乐器，逐一试听、靠耳朵评判，附有 A/B 试听，就在风格提示词旁边的速查表里。配图由图像模型绘制：有些乐器画得与实物不完全一样。
- **主动出现的指南。** 当工作室首次在浏览器中打开时，指南会在一分钟后自动打开。

## <a id="measured"></a>实测

| | |
|---|---|
| 一首 4:00 的歌，YuE2-RS-FTW-4.6B v2，完整计划（乐谱优先），Heun 64 步（默认），RTX 3090 | 约 205 秒（每秒歌曲 0.86 秒，36 首 3 至 8 分钟歌曲的中位数，2026 年 12 月）；256 链解码录音时，约多 11 秒（171 首歌） |
| 同上，使用 Multistep · AB2 64 步 | 约 150 秒（每秒歌曲 0.64 秒，471 首歌） |
| 同上，使用 Multistep · AB2 64 步，Intel Arc Pro B50 | 约 9 分钟（每秒歌曲 2.2 秒，155 首歌） |
| 一首 6:12 的歌，YuE2-3B，直接模式，RTX 3090 | 135 秒（2026 年 10 月） |
| 一首 7:25 的歌，YuE2-3B，完整计划，RTX 3090 | 212 秒（2026 年 10 月） |
| 在 YuE2-RS-FTW-4.6B 上训练 LoRA，bf16，秩 16 · 32，最长 7:00 的歌曲 | 峰值时占用 14.9 GB 显存（2.2.2 版本；之前为 21.3 GB） |
| 在 YuE2-3B 上训练 LoRA，bf16，秩 16，148 首歌 | 每步 2.1 秒，12 GB（2026 年 10 月） |
| 在 YuE2-3B 上训练 LoRA，bf16，秩 32，42 首完整歌曲 | 每步 6.7 秒，18 GB（2026 年 10 月） |
| 捕获到损坏的乐谱 | 运行后 15 秒 |

## <a id="the-ring-yue2-against-suno-v6-and-musicful"></a>擂台：YuE2 对阵 SUNO v6 与 Musicful

二十张曲目卡，每张有一行风格描述和一段歌词，原封不动地发给每一方：SUNO v6 和 Musicful V3 按其服务交付的原样，我们的则直接取自引擎、未经处理，每个峰值都完整保留。十方：原版 YuE2-3B、我们的微调 RS-FW 的三个存档点和 RS-TW 2.0 的两种强度，于十一月演唱，每张卡片两个种子，且没有哪个被特意选中；以及我们自己的模型，**YuE2-RS-FTW-4.6B**：v1 使用其最终权重（30.11–01.12.2026，每张卡片两段录音）和 v2（13.12.2026，每张卡片两个种子，由 256 链解码，即当时工作室在 NVIDIA 显卡上的解码器）。**[并排收听它们](https://ruachstudio.art/zh/#ring)**，在官网上，每个文件都调整到同一响度，在同一秒切换名字。自 2026 年 12 月 28 日起，官网上有四十张曲目卡：新的二十张由 SUNO v6.1 Pro 演唱，在那里有单独的表格；这里是最初的二十张。

FW 和 TW 是我们对 YuE2 3B 的两个微调的代号：第一波（First Wave）和海啸波（Tsunami Wave）。海啸波在 109,250 首曲目、约 6,650 小时上训练：66.7% 的时长是器乐，31.6% 是演唱，1.8% 是说话。人声的语言有英语（时长的 7.0%）、俄语（5.8%）、希伯来语（1.7%）、希腊语和乌克兰语（各 0.6%）、法语和西班牙语（各 0.5%）、葡萄牙语（0.3%）、意大利语（0.2%），以及另外十四种各占不到 0.1% 的语言；15.9% 的时长里能听到人声，但其语言未能识别。RS-TW 2.0 是其 epoch 2.0 以两种强度合并到 RS-FW 2.4 上：×0.75，工作室从 2.0.6 到 2.1 的默认值；以及 ×0.9，更猛烈，但不保证稳定。YuE2-RS-FTW-4.6B 是 m-a-p 的 YuE2-3B，从 28 层增加到 38 层并进一步训练：[其页面](https://ftw.ruachstudio.art)讲述了过程。

4.6B 的录音是为它自己的擂台演唱的，并且在保留之前都听过：在少数几张卡片上，某个种子在唱得不好后被重新演唱，所以它这两列比十一月的各列略占便宜，那时没有做任何挑选。

<table>
<thead>
<tr><th rowspan="2">原始测量值，均值</th><th rowspan="2">SUNO v6</th><th rowspan="2">Musicful V3</th><th rowspan="2">YuE2-3B</th><th colspan="5">Ruach Studio (RS-…) 对 YuE2 3B 的微调</th><th colspan="2">YuE2-RS-FTW-4.6B</th></tr>
<tr><th>FW 0.7</th><th>FW 1.5</th><th>FW 2.4</th><th>TW 2.0 ×0.75</th><th>TW 2.0 ×0.9</th><th>v1</th><th>v2</th></tr>
</thead>
<tbody>
<tr><td>Whisper 歌词错误率，在混音上，%（越低越好）</td><td>23.1</td><td><b>19.5</b></td><td>19.6</td><td>19.5</td><td>27.8</td><td>21.8</td><td>22.2</td><td>26.2</td><td>22.7</td><td>21.8</td></tr>
<tr><td>Whisper 歌词错误率，在分离出的人声上，%（越低越好）</td><td>27.4</td><td><b>19.6</b></td><td>21.6</td><td>24.7</td><td>30.6</td><td>28.5</td><td>27.5</td><td>33.7</td><td>32.0</td><td>26.7</td></tr>
<tr><td>安静处的沙声，6–16 kHz，dB（越低越好）</td><td>-15.7</td><td>-14.8</td><td>-17.6</td><td><b>-18.1</b></td><td>-17.3</td><td>-17.3</td><td>-17.9</td><td>-17.5</td><td>-15.1</td><td>-15.6</td></tr>
<tr><td>杂散的持续音（越低越好）</td><td>2.20</td><td>1.90</td><td>4.33</td><td>2.00</td><td>2.27</td><td>2.23</td><td>2.15</td><td>1.60</td><td>0.90</td><td><b>0.82</b></td></tr>
<tr><td>解码器在高频的 25 Hz 嗡声，dB，相对于音乐自身的谱线；普通音乐读数为 −2 到 +2（越低越好）</td><td>0.1</td><td><b>0.0</b></td><td>2.1</td><td>1.6</td><td>1.6</td><td>1.6</td><td>1.4</td><td>1.8</td><td>1.3</td><td>0.9</td></tr>
<tr><td>20–60 Hz 低频占比，dB</td><td><b>-8.6</b></td><td>-10.2</td><td>-10.0</td><td>-9.6</td><td>-9.9</td><td>-10.4</td><td>-10.0</td><td>-9.8</td><td>-10.0</td><td>-15.0</td></tr>
<tr><td>交付时的响度，LUFS</td><td>-15.5</td><td>-14.2</td><td>-14.5</td><td>-14.7</td><td>-14.7</td><td>-14.4</td><td>-14.6</td><td>-14.8</td><td><b>-13.9</b></td><td>-13.5</td></tr>
<tr><td>交付时的真峰值，dBTP</td><td><b>-3.4</b></td><td>-0.5</td><td>-0.2</td><td>-0.2</td><td>-0.1</td><td>-0.2</td><td>-0.3</td><td>-0.1</td><td>-0.2</td><td>-0.2</td></tr>
<tr><td>测量的录音数</td><td>20</td><td>20</td><td>40</td><td>40</td><td>40</td><td>40</td><td>40</td><td>40</td><td>40</td><td>39</td></tr>
</tbody>
</table>

加粗的是每一行在十方中的最佳值：越低越好的取最低值；响度取最接近 −14 LUFS，真峰值取从下方最接近 −1.0 dBTP，20–60 Hz 低频占比取最高（低频更密实）。

全部 359 段录音在十二月用同一标准对每一方重新测量：2.2.0 lab 服务的仪表，以及同一张显卡上的 Whisper，因此八个十一月的列读数与十一月表格中略有不同。

每一方都由 Whisper large-v3 在 RTX 3090 上试听，混音和人声都一样：第一行 Whisper 在混音上，第二行在分离出的人声上，BS-Roformer 会把一段录音中的所有人声从音乐中分离出来，主唱、和声与合唱一起，从不单独分离主唱。没有音乐时，Whisper 有时会丢掉整句歌词，并在停顿处写出没有人唱过的词，每一方都是这样，所以最好把两行放在一起读。

他们交付的是经过母带处理的，我们的则直接出自解码器自身的电平，每个峰值都完整保留：响度留给母带处理，这是精修室的工作。不同的种子和提示词在每一方听起来都不一样；擂台展示的是品质和分布，而不是最终排名。十一月的表格及其测量方式见[模型卡](https://huggingface.co/goldhub/YuE2-RS-Finetunes)。

### <a id="what-the-spectrum-says"></a>频谱说明了什么

十一月测量的最初八方：300 个录音，我们六方各 40 个，SUNO v6 20 个，Musicful V3 40 个。每个录音先统一到 −14 LUFS，响度大占不到便宜；每条曲线都是该录音各频段相对其总功率的电平，所以比较的只是形状。我们的是引擎的原始输出，他们的经过母带处理，因此下面的一部分差距来自母带。四张图在[官网](https://ruachstudio.art/zh/#spectrum)上。

- **直到最后一个八度，都是同一条曲线。** 从 100 Hz 到 10 kHz，八方的平均曲线彼此相差不超过 5.2 dB；高于 16 kHz，它们分开了。Musicful V3 在 40 个录音中有 38 个在 16 kHz 以上什么也没有保留，SUNO v6 在那里保留得最多（16–20 kHz 为 −31.0 dB），我们的在 −39.3 到 −42.3 dB 之间。
- **空气感：他们的亮 2.3 到 4.6 dB。** 在空气感频段 8–16 kHz，SUNO v6 和 Musicful V3 分别位于其录音功率的 −19.4 和 −19.6 dB，我们的六方在 −21.8 到 −24.0 dB 之间。母带处理通常会提升空气感，而我们的还没有经过任何母带：在工作室里，那是精修室的事。
- **峰值与动态：我们的起伏更大。** 峰值因数，即峰值高出平均值的部分：SUNO v6 14.4 dB，Musicful V3 15.7 dB，我们的 16.2 到 16.6 dB；响度范围：他们 5.9 和 6.0 LU，我们 6.4 到 7.0 LU。十二月对原始录音的测量，4.6B 的峰值因数和范围：v1 15.9 dB 和 5.9 LU，v2 16.2 dB 和 6.3 LU；且 v2 在低频比其他所有方都轻，超低音 20–60 Hz 为其录音功率的 -15.0 dB，低音 60–150 Hz 为 -7.6 dB，而其他九方为 -8.6 到 -10.4 和 -4.3 到 -6.0 dB。RS-TW 2.0 ×0.9 是我们的微调中最宽的，16.6 dB 和 7.0 LU，与原版 YuE2-3B 一样宽；×0.75 更收敛，16.2 dB 和 6.6 LU。
- **四种强度，一篇诗篇。** 盲测集：十二张卡片，在 RS-FW 2.4 之上以 RS-TW 2.0 的四种强度演唱，每种强度用同一个种子。在希腊语的诗篇 22 上，从 ×0.75/0.75 到 ×0.8/0.8 的一步，让 20–60 Hz 的超低音少了 36 dB；在全部十二张卡片中，×0.75/0.75 在 12 张卡片中有 6 张最接近擂台自身的中位曲线，平均距离 4.1 dB，其他为 4.8 到 5.2 dB。这就是为什么在 2.0.6 中 ×0.75 是工作室的默认，而 ×0.9 是不承诺稳定性的那一个。

用我们自己的代码在 CPU 上测量：1/3 倍频程频段取自 Welch 频谱，响度及其范围依据 ITU-R BS.1770-4 和 EBU Tech 3342。

<a id="into-your-daw-experimental"></a>

## <a id="into-your-daw-beta"></a>送进你的 DAW（测试版）

**测试版：它能用，也检查过，但还需要在别的机器和工程上经受考验。如果你打开了我们的工程，请在 [Discussions](https://github.com/igrbible/Ruach_Studio/discussions) 中告诉我们情况如何。** 离开工作室的方式有两种，且只有两种：混好的音轨原样导出（WAV、FLAC、MP3），或将整个录音送入你自己的 DAW，在那里完成后续工作。导出到 DAW 的选项在录音的菜单和精修室中。音频和工程都不会从那里回来；REAPER 能给工作室的，是一首歌的构成要素：它的歌词，以及来自其 MIDI 条目的旋律。

**分轨返回与 DAW 的混音**（2.2.0，实验性；引擎 → 默认 → *DAW: next features*，位于 Expert sampling 旁边，默认关闭，直到你开启）：在你的 DAW 中处理过的分轨，以其轨道的长度和采样率，作为该轨道的新版本返回（工作室 DAW 中该轨道的菜单，*Bring a stem back…*，或 REAPER 的动作 *Send stem to the Studio*，位于 [`extras/reaper/`](extras/reaper/README.md)）；当录音在工作室的 DAW 中打开时，工程携带 DAW 播放时的混音：每个轨道的版本、电平、声像、静音、独奏和自动化（由 REAPER 7.81 渲染，与工作室自身的混音匹配至 −109 dBFS 及以下；已对照格式的 schema 和 Bitwig 6.1.4 自带的 DAWproject 库的读取器检查）；工作室的 EQ、压缩器、发送和总线在工程的注释中命名。

| DAW | 工作室提供的内容 | 下载 | 试用 | 许可证 |
|---|---|---|---|---|
| **REAPER** (Cockos) | 一个工程：混音和每个分轨、MIDI 乐谱、速度和拍号、作为区间的段落、时间线上的歌词；以及 REAPER 内的三个动作（[`extras/reaper/`](extras/reaper/README.md)）：从时间选区和其 MIDI 制作的歌曲、导入的录音 | [reaper.fm/download.php](https://www.reaper.fm/download.php)：Linux x86_64、i686、aarch64、armv7l（`.tar.xz`） | 60 天，全部功能，无需注册 | $60（个人、年收入低于 $20,000 的企业、教育、非营利）或 $225 商业；免费升级至 8.99（[购买](https://www.reaper.fm/purchase.php)） |
| **Bitwig Studio** | 一个 DAWproject：混音和每个分轨、作为音符轨的乐谱、作为标记的段落、其注释中的风格和歌词 | [bitwig.com/download](https://www.bitwig.com/download/)：Ubuntu `.deb` 或 Flatpak | 注册后 30 天无限制 | Essentials $99、Producer $199、Studio $399（[购买](https://www.bitwig.com/buy/)） |

目前已检查：REAPER 7.81 可打开工程并运行操作（在 Xvfb 下，由工作室自己的测试框架执行）；DAWproject 文件通过了格式架构（`Project.xsd`）验证，并可被 Bitwig 6.1.4 的 DAWproject 库读取，但我们尚未在 Bitwig 中实际打开。Studio One 和 Cubase 在 Windows 和 macOS 上也能读取 DAWproject；目前尚无人告知我们它们导入我们的工程的情况。Waveform 暂不提供：Waveform 14 打开我们的工程时为空。价格和版本信息来自 2026 年 10 月 3 日各厂商页面；可能会有变动。

## <a id="requirements"></a>系统要求

在 Viktor 的设备上制作并测试：

- **Forge**，工作室的机器：`Description: Ubuntu 24.04.4 LTS`，内核 7.0，NVIDIA 驱动 595.71，CUDA 12.8；三块 RTX 3090（每块 24 GB）和一块 Intel Arc Pro B50（16 GB）；Xeon E5-2697A v4（64 线程），251 GB RAM；Python 3.12.3，gcc 13.3，cmake 3.28，ffmpeg 6.1。
- **笔记本电脑**，通过 VPN 使用工作室（浏览器、REAPER、Waveform 14、Bitwig）：`Description: Ubuntu 24.04.5 LTS`，一块 Quadro RTX 5000。

所需条件：

- Linux，或测试版的 Windows 11，以及支持 CUDA 的 NVIDIA 显卡。24 GB 可运行全部（BF16 合成，bf16 训练）；较小显卡使用较小的模型副本（Q8_0 3.8 GB、Q6_K、Q5_K_M）。LoRA 训练：YuE2 3B 在 rank 16 时需要 16 GB，4.6B 需要 24 GB。
- Intel Arc 显卡以测试版运行引擎（我们自己的工作室每天都在 Arc Pro B50 上唱歌，但尚无他人告知其使用情况；oneAPI，`./build.sh --sycl`），在引擎 → GPU 中选为工作室的显卡：所有模式的歌曲、适配器、扩展；训练、画室和精修室的 GPU 步骤仍依赖 NVIDIA（[INSTALL.md › Intel Arc（测试版）](INSTALL.md#intel-arc-beta)）。
- **AMD（测试版，Vulkan）**：AMD Radeon 显卡或其他 Vulkan GPU 可通过 ggml 的 Vulkan 后端运行引擎，无需 ROCm：Linux 下 `./build.sh --vulkan`，自 2.1.0 起 Windows zip 中为 `engine\vulkan`。这是测试版，在 AMD 显卡上确实能唱：[SoniC](https://github.com/PrEzi3) 在 Windows 下用 Radeon RX 7900 XTX 运行了 2.1.0 和 2.1.1，一首 5:26 的歌曲用时 5:43，一首 4:29 的约用时 4:10，两首都用 YuE2-3B（[#19](https://github.com/igrbible/Ruach_Studio/issues/19)）。自 2.2.2 起，声音解码器全程留在显卡上：在这张卡上，一首 4:29 的歌曲解码只需 7 秒，此前为 105 秒。2.2.3 的“AMD：新路径”（一个默认关闭、需手动打开的实验性开关）在这张卡上，用 BF16 的 YuE2-RS-FTW-4.6B 唱一首约 4:08 的歌曲，从 545 秒降到 296 秒；其他 AMD 显卡还没有人试过。engival 在同型号显卡上使用他们自己的引擎（非本引擎）测试了我们的 x3 解码器：一首 155 秒的歌曲用时 5.0 秒（[STATUS_X3.md](https://github.com/engival/yue2.cpp/blob/HEAD/src/STATUS_X3.md)）。自动模式仅在无 NVIDIA 显卡响应而有 Vulkan GPU 响应时选用它，也可在引擎 → 硬件 → GPU → 计算引擎中手动选择（[INSTALL.md › AMD（测试版，Vulkan）](INSTALL.md#amd-beta-vulkan)、[INSTALL_WINDOWS.md › AMD（测试版，Vulkan）](INSTALL_WINDOWS.md#amd-beta-vulkan)；反馈请提交至 [#19](https://github.com/igrbible/Ruach_Studio/issues/19)）。工作室的监控器无需 NVIDIA 工具即可读取此类显卡：在 Linux 上通过 amdgpu 自身的文件（负载、内存、温度、功耗、占用者），在 Windows 上通过其 GPU 计数器（负载和内存；Windows 不提供温度和功耗），无法读取的数值会显示为短横线并附原因，绝不显示 0 %。
- 安装所需磁盘空间：16 GB 或更小显存的显卡约 30.4 GB，24 GB 显卡约 33.7 GB，逐文件计算：程序 0.9 GB，两个 Python 环境 16.5 GB，模型 13.0 或 16.3 GB（YuE2-RS-FTW-4.6B v2、m-a-p 的 YuE2-3B、两个解码器和转录器）；其他房间仅在使用时下载，全部下载需 131 至 249 GB：[下载内容](#what-it-downloads) 列出了各部分。你的录音需要更多空间。
- CUDA toolkit 12.8、`git`、`cmake`、`gcc`/`g++`、`python3.12`、`ffmpeg`、`curl`。FLAC 无需额外依赖：引擎自行编码，精修室和导出通过 ffmpeg。
- 仅测试需要：`flac` 和 `metaflac`（`sudo apt install flac`）用于 FLAC 测试，以对照参考编码器检查引擎编码器；Node.js 22+ 和 Chrome 或 Chromium 用于页面测试。

**工作室在 7777 端口响应**：本机访问 http://127.0.0.1:7777，网络内访问 http://ITS-ADDRESS:7777。通过 https 或在本机上，Chrome 和 Edge 可从地址栏将其安装为应用：一个具有独立窗口和图标、内容相同的 PWA 网页应用，不会离线保存任何内容。[INSTALL.md](INSTALL.md) 逐步指导安装（Windows 11 和 Apple Silicon 的 Mac 有各自的安装包：[Windows 和 macOS](#windows-and-macos-native-beta)）；[INSTALL_by_LLM_Agent.md](INSTALL_by_LLM_Agent.md) 是供 AI 智能体使用的相同指南。

**Pinokio（仅 Linux，不受支持）**：一个最小菜单，可像 [INSTALL.md › 一键脚本](INSTALL.md#in-one-script) 那样安装并启动工作室；在 Windows 和 macOS 上，请使用工作室的独立安装包。

**从 Pinokio 安装迁移**：自 2.1.0-rc3 起，Pinokio 不再受支持。其文件夹保留了你的模型（`models/`）、LoRA 和设置（`user/`）以及歌曲（`outputs/`）；[INSTALL.md › 从 Pinokio 安装迁移](INSTALL.md#moving-from-a-pinokio-install) 可在此基础上安装工作室。

## <a id="linux-appimage"></a>Linux：AppImage

一个文件，无需构建：内含工作室及其引擎、Python、ffmpeg 和自有 C 库，用于 x86-64 的 Linux。自 2.0.7 起，无论系统使用哪个 glibc 都能运行：它自带了 glibc（在 Debian 10 和 CentOS 7 上离线测量，也在 Ubuntu 22.04 和 24.04、Debian 12 和 Fedora 41 上测量）。自 2.0.9 起，除了 NVIDIA 驱动外不从系统获取任何库，因此库为较新 glibc 构建的系统（Arch、CachyOS、最新的 Fedora）不再会使其停止（[#10](https://github.com/igrbible/Ruach_Studio/issues/10)）。

从 [v2.2.4 版本](https://github.com/igrbible/Ruach_Studio/releases/tag/v2.2.4) 下载 `RuachStudio-2.2.4-core-x86_64.AppImage`（1.3 GB）及其 `.sha256`，然后：

```bash
sha256sum -c RuachStudio-2.2.4-core-x86_64.AppImage.sha256
chmod +x RuachStudio-2.2.4-core-x86_64.AppImage
./RuachStudio-2.2.4-core-x86_64.AppImage
```

**首先会出现一个独立窗口**，离线时也会出现：它显示工作室正在做什么、缺少什么以及是否有网络，在工作室响应时打开页面（*Open the Studio*），并在你关闭窗口时停止工作室。没有桌面环境，或设置 `RUACH_NO_WINDOW=1` 时，AppImage 像以前一样在终端中显示信息。

**首次启动**会列出所需的每个模型及其大小、总大小和可用磁盘空间，在你确认之前不会下载任何东西：窗口里有两个按钮（有网络时才能点击），终端里也是同样两个选项。*Sing now* 为 6.2 GB，低于 7 GB 的显卡为 5.1 GB，低于 4.5 GB 为 4.0 GB：默认主干模型和两个解码器，有词就能唱出任何歌；没有下载的部分会在它自己的房间里说明，并带有下载它的按钮。*Everything* 会下载工作室的默认主干模型 YuE2-RS-FTW-4.6B 的 Q8_0 量化（显存低于 7 GB 的显卡为 Q6_K）、m-a-p 的解码器（0.53 GB，也用于翻唱编码和上传）以及我们的 YuE2-VAE-RS x3 v2（0.8 GB），自 2.1.0-rc2 起还包括 YuE2 的其余部分：m-a-p 自己的主干模型（采用适合显卡的量化）和用于翻唱的转录器及其 Refined 模式（2.9 GB）。在 24 GB 显卡上为 16.3 GB，在 7 GB 或更大的显卡上为 13.0 GB，更小的显卡（Q6_K）为 10.9 GB，在处理器或低于 4.5 GB 的显卡上为 6.9 GB（仅 m-a-p 的 YuE2-3B Q5_K_M）。其他所有内容在你需要时从 **引擎 → 模型** 下载：用于歌词检查的 Whisper、我们的其他解码器、超分以及 LoRA。分轨和 256 链需要带 PyTorch 的完整 Python（`lab/install-venv.sh`），AppImage 并不包含：在那里由 RS x3 解码歌曲。页面在 http://127.0.0.1:7777 打开；工作室将其文件保存在 `~/.local/share/ruach-studio`（设置 `RUACH_HOME=/another/disk` 可存到其他位置）。

**GPU** 需为 NVIDIA 显卡，驱动版本 570 或更新：RTX 20xx、30xx、40xx 和 50xx，GTX 16xx，Quadro RTX 以及 RTX A 和 Ada 显卡，A100 和其他 Ampere 显卡，H100 和 H200，B200 和 B300。Pascal 和 Volta 作为实验性支持运行（GTX 10xx、Quadro P、Tesla P4 和 P40、Titan V、V100）。在其他显卡上或没有显卡时，工作室在处理器上计算，速度较慢；`CUDA_VISIBLE_DEVICES= ./RuachStudio-2.2.4-core-x86_64.AppImage` 可让它在任何显卡上都这样运行。

**更新**就是启动下一个 AppImage 来替代当前这个：你的模型、歌曲和设置保持不变，它的首次启动只询问你已有模型中发生变化的部分。在终端中使用 `--fetch-models --only whisper,transcriber`（或在 `--fetch-models` 后加 `--help`）可获取这些包。

<a id="windows-and-macos-native-beta"></a>

## <a id="windows-beta-and-macos-experimental-native"></a>Windows（测试版）和 macOS（实验版），原生版本

自 2.0.9 起，工作室以一个 zip 文件的形式提供，用于 **Windows 11**（x64），另一个用于 **Apple Silicon 的 Mac**（macOS 13.3 及更高版本）：均可从 [v2.2.4 版本](https://github.com/igrbible/Ruach_Studio/releases/tag/v2.2.4) 获取：无需 WSL2、无需 Docker、无需构建。两者均未签名。**Windows 版是测试版。** 已经有人在 NVIDIA 显卡上用它唱歌，音乐人、资料馆和精修室都在上面使用，每次发布前我们会在一个 Windows 11 虚拟机中运行数小时；2.2.4 时它用上了我们的一块 RTX 3090，此前没有显卡；训练室只在 Linux 上运行（[逐房间](INSTALL_WINDOWS.md#room-by-room)）。**Mac 包是实验版**：GitHub 的构建器生成它，在 Mac 上打开，看到引擎和工作室服务启动，并在处理器上唱出几秒钟，但我们这里没有 Mac，还没有人告诉我们用它完整制作出一首歌，还有一份“出来的是噪声而不是歌声”的报告尚未解决（[#41](https://github.com/igrbible/Ruach_Studio/issues/41)）。无论哪个平台，告诉我们用得怎么样，就是最大的帮助。将新 zip 解压覆盖到旧文件夹即可就地更新：歌曲、设置和模型保持不变，新版本的包在其首次启动时获取，安装集合后来新增的模型（2.1.0-rc2：转录器）从 引擎 → 模型 获取。

- **Windows 11**：解压到一个路径较短的文件夹（例如 `C:\RuachStudio`：Windows 的 260 字符路径限制会影响工作室的 Python 环境），然后双击 `RuachStudio.exe`（自 2.1.0-rc1 起：lab 服务和引擎在后台运行，其日志保存在 `logs\` 目录下，便于测试者报告问题；`launcher\RuachStudio-console.cmd` 仍以旧方式启动，每个进程在一个控制台窗口中运行，且不保存日志）。首次启动会将 Python 3.12、lab 服务所需的包以及一首歌曲所需的模型下载到此文件夹内，然后在你的浏览器中打开工作室。压缩包内包含两个引擎：适用于 NVIDIA 显卡（从 Pascal 架构，计算能力 6.1，到 Blackwell 架构）的 CUDA 12.8 版本，以及一个适用于处理器（AVX2）的版本，启动时会根据 `nvidia-smi` 的检测结果自动选择；2.1.0-rc3 之后增加了第三个引擎 `engine\vulkan`，这是适用于 AMD 及其他 Vulkan GPU 的测试版（[INSTALL_WINDOWS.md › AMD (beta, Vulkan)](INSTALL_WINDOWS.md#amd-beta-vulkan)）。在 Pascal 或 Volta 架构的显卡上，歌曲生成在显卡上运行，而 lab 服务自身的工作则在处理器上运行，因为 PyTorch 的 CUDA wheel 包要求计算能力从 7.5 开始。解压前请先解除压缩包的锁定（右键点击压缩包，选择*属性*，点击*解除锁定*）：使用*全部提取…*功能会将 Windows 的下载标记传递给每个文件，导致每次启动时 Windows 都会询问「打开文件 – 安全警告」；如果 SmartScreen 询问，请选择*更多信息 → 仍要运行*。
- **搭载 Apple Silicon 的 Mac**：解压后打开 `RuachStudio.command`；引擎运行在 Metal 上，其量化版本会根据 Mac 的内存自动选择。Gatekeeper 会阻止首次启动：右键点击 → *打开*，或进入系统设置 → 隐私与安全性 → *仍要打开*。

## <a id="dependencies"></a>依赖项

工作室所使用的一切组件及其用途。引擎随仓库提供；其余部分由指定的脚本获取、固定版本并检查。

**引擎**（`build/` 目录，由 `build.sh` 编译）：

| | 用途 | 许可证 |
|---|---|---|
| [yue2.cpp](https://github.com/ServeurpersoCom/yue2.cpp)，含我们的修改 | 音乐引擎与工作室的服务器 | yue2.cpp MIT；我们的修改 AGPL-3.0-or-later，其中两项也以 MIT 提供（[build/LICENSE-RUACH.md](build/LICENSE-RUACH.md)） |
| [ggml](https://github.com/ggml-org/ggml) | GPU 上的模型（CUDA） | MIT |
| [cpp-httplib](https://github.com/yhirose/cpp-httplib) · [yyjson](https://github.com/ibireme/yyjson) · [minimp3](https://github.com/lieff/minimp3) | HTTP · JSON · MP3 解码 | MIT · MIT · CC0 |
| 我们的 FLAC 编码器（`build/src/flac-enc.h`） | FLAC 下载与播放器 | AGPL-3.0-or-later |

**系统**（你的包管理器）：NVIDIA 驱动与 CUDA toolkit 12.8（`nvcc`）、`git`、`cmake` 3.24+、`gcc`/`g++` 13、`ninja`（可选，更快）、带 `venv` 的 `python3.12`、`ffmpeg`（解码、精修室、导出，那里的 MP3 和 FLAC）、`curl`。

**Python**（`lab/requirements.txt`，由 `lab/install-venv.sh` 安装到 `.venv`）：

| | 用途 |
|---|---|
| torch 2.11、torchaudio、torchvision（CUDA 12.8） | lab 服务的每个 GPU 任务、训练室 |
| audio-separator 0.47 | 分轨：BS-Roformer、htdemucs_ft |
| faster-whisper 1.2.1 | 歌词检查、卡拉 OK 计时、按文本裁剪 |
| transformers（低于 5） | 用于乐器探测的 CLAP、用于封面提示词的 Qwen3-4B |
| soundfile、numpy、audioread、mutagen | 音频输入输出、MP3 标签 |
| yt-dlp | 用于乐器集的长录音音频 |
| scipy、matplotlib | 数字网关、DAW 的渲染与度量；绘制前后对比 |
| c2pa-python 0.38、cryptography | 下载内容的内容凭证（C2PA），由安装自带的证书签名 |
| [UniverSR](https://github.com/woongzip1/UniverSR)（克隆到其测试提交） | 超分 |

**画室的 Python**（`lab/requirements-art.txt`，由 `lab/install-venv.sh --art` 安装到其自己的 `.venv-art`）：torch 2.11 与 torchvision；transformers 5（Qwen-Image 的文本编码器、提示编写器、内容过滤器）；diffusers 0.41（Qwen-Image 2512 与 2.1）与 gguf（量化 transformers）和 peft（LoRA）；scipy（Beta 调度）；[spandrel](https://github.com/chaiNNer-org/spandrel) 0.4（超分器，MIT）；omegaconf、rotary-embedding-torch 与 OpenCV，无头（影像室的 SeedVR2）。

**朗读**不需要自己的 Python：Drama 3 通过 [audio.cpp](https://github.com/0xShug0/audio.cpp) 朗读，该文件由 `tools/narrator-setup.sh` 在此构建（适用于 NVIDIA 显卡或处理器，对于 Intel Arc 则通过 Vulkan）。

**模型**（`fetch-models.sh`，以及用于额外模型的 `heresy/fetch-heresy.sh`），全部来自 [goldhub/Ruach_Studio_Models_v2](https://huggingface.co/goldhub/Ruach_Studio_Models_v2) 的固定版本，每个文件字节对字节与其作者发布的一致（SheetSage2 F32 由工作室转换一次），但分轨模型、Kit 的三个无许可证适配器、完整的 Qwen2.5-Omni-7B 来自其作者，以及 Ruach Studio 自己的合并模型和解码器来自其自己的仓库的固定版本；大小、来源和许可证见该仓库的卡片及其 `MANIFEST.tsv`：

| | 用途 | 许可证 |
|---|---|---|
| YuE2-3B（GGUF：BF16、Q8_0、Q6_K、Q5_K_M） | 歌曲 | CC BY-NC 4.0 |
| YuE2-RS-FTW-4.6B v2，Ruach Studio 自己的模型，自 2.2.0 起为工作室的默认模型（v1 自 2.1.0；m-a-p 的 YuE2-3B 从 28 层扩展到 38 层），以 Q8_0 提供（较小显卡用 Q6_K）；其 BF16 · 额外（[goldhub/YuE2-RS-FTW-4.6B_v2](https://huggingface.co/goldhub/YuE2-RS-FTW-4.6B_v2)） | 歌曲 | CC BY-NC-SA 4.0 |
| YuE2-RS-TW 2.0 ×0.75，Ruach Studio 自己的微调，自 2.0.6 至 2.1.0 为工作室的默认模型；RS-TW 2.0 ×0.9 与七个 RS-FW 合并模型 · 额外（[goldhub/YuE2-RS-Finetunes](https://huggingface.co/goldhub/YuE2-RS-Finetunes)） | 歌曲 | CC BY-NC-SA 4.0 |
| IRA 合并模型与五个 IRAE（YuE2-3B 融入了 Mothersuperior 的 Instrumental 和 Real Audio，IRAE 则在此基础上叠加了 monsterovich 的 Epic Trailer）· 额外（[goldhub/YuE2-3B-Ruach_Studio-IRA-Merge](https://huggingface.co/goldhub/YuE2-3B-Ruach_Studio-IRA-Merge)） | 其他声音引擎 | CC BY-NC 4.0 |
| YuE2-VAE-RS x3 v2，Ruach Studio 自己的解码器，也是默认解码器（m-a-p 的 Standard 放大三倍并在音乐上训练，float32）；x3 v1、v3.1、v3.2，以及 256 链（U1 和 D256，供 NVIDIA 显卡选用）· 额外（[goldhub/YuE2-RS-Finetunes, VAE-RS/](https://huggingface.co/goldhub/YuE2-RS-Finetunes/tree/main/VAE-RS)） | 声音解码器 | CC BY-NC 4.0 |
| YuE2-Vae（Standard） | 编码器（翻唱、上传），以及我们之外的解码器 | CC BY-NC 4.0 |
| Blend 0.666（[Mothersuperior/YuE2-Vae-merge-0.666](https://huggingface.co/Mothersuperior/YuE2-Vae-merge-0.666)），工作室至 2.0.6 的解码器 · **自 2.0.7 起排除** | 现在无：用它解码的录音保留其解码器名称 | CC BY-NC 4.0 |
| SheetSage2 与 MERT-v2-FullSong | 从录音编写的乐谱（翻唱、从声音得到的录音乐谱） | CC BY-NC 4.0 |
| SheetSage2-Refined（anime-song 的微调，采用我们的 F16 GGUF）· 额外 | 转录器的 Refined 模式 | CC BY-NC 4.0 |
| Kit 的 LoRA 库：Instrumental 与 Real audio（Mothersuperior）、sv-billie、DreamPop v2、J-pop | 器乐片段、风格、真实音频的声音 | CC BY-NC 4.0 |
| Whisper large-v3（CTranslate2） | 歌词检查、时间轴 | MIT |
| BS-Roformer ep317 · htdemucs_ft | 分轨（人声，四个） | 作者未声明 · MIT |
| 分轨器的引擎 · 额外（引擎 → 模型与 LoRA：Stemmer 引擎，4.6 GB）：six 和 eight 自己的，BS-Roformer-SW（six、eight），becruily 的 karaoke Mel-Roformer 和 UVR 的 17_HP-Wind_Inst（eight）· BS-Roformer-Leap Xe（pcunwa）· karaoke Mel-Band Roformer（aufr33、viperx）· MDX23C DrumSep（aufr33、jarredou）· HTDemucs 6s（Meta） | 分轨，每个阶段的引擎在分轨节点中选择 | 作者未声明（从作者处获取，从未镜像）· MIT（HTDemucs 6s） |
| UniverSR | 超分 | CC BY 4.0 |
| Apollo-vocal（baicai1145，基于 JusperLee 的 Apollo） | 声音超分包 | CC BY-NC-SA 4.0（模型的代码 CC BY-SA 4.0） |
| FlashSR（Jaekwon Im）· 首次使用时：权重来自我们的模型仓库，代码来自他 | 声音超分包 | 权重 Apache 2.0，他的代码 MIT（正如他于 2026 年 10 月 20 日所述） |
| Qwopus3.5-9B-v3（Jackrong 的，基于 Qwen3.5-9B；我们 AutoRound 量化的 GGUF，通过 [llama.cpp](https://github.com/ggml-org/llama.cpp) 的 llama-server 运行，由 `launcher/extras.sh` 构建）· 额外 | 写作室自己的语言模型：对 12 GB 显卡质量好，对 8 GB 紧凑 | Apache-2.0 |
| Qwen2.5-Omni-7B（GGUF，通过 [llama.cpp](https://github.com/ggml-org/llama.cpp) 运行，由你构建）· 额外 | 训练集的风格聆听者 | Apache-2.0 |
| Qwen3-4B-Instruct-2507 · 额外 | 封面的提示词编写器 | Apache-2.0 |
| 内容过滤器（Falconsai 的 nsfw_image_detection）· 额外 | 画室以及录音封面绘制的每张图片都会经过它 | Apache-2.0 |
| Qwen-Image 2512（各部分来自 Qwen；transformer 为 unsloth 的 GGUF Q4_K_M 或 Q6_K）配 Lightning 的 8 步（lightx2v）· 额外 | 画室的画家，录音封面 | Apache-2.0 |
| Qwen-Image 2.1 · 额外 | 画室中通过文字编辑的画家；其 fp8 微调作为画笔，Turbo 4 步和 Outpaint 使用各自作者的适配器，由你从 Civitai 获取 | Qwen 研究许可证：不可商用；适配器遵循其作者条款 |
| 你放入 `models/artist/upscalers/` 的超分器（ESRGAN、DAT、HAT、SPAN…） | 画室的超分 | 各自自己的许可证 |
| Fish Audio Drama 3（35B MoE，3B 激活），我们的 GGUF 量化 Q4_K、Q6_K 和 Q8_0，附其 LICENSE 和 NOTICE，采用朗读自己的固定版本 · 额外 | 朗读的声音 | Fish Audio 社区许可证 1.0：可用于研究与非商业用途；你和你的关联方每年从所有来源获得的总收入低于 500,000 美元时，也可用于商业用途（超过后，通知 Fish Audio 并改用他们的许可证）；任何收入下都不得为他人提供托管的语音或声音克隆服务；未经同意，不得使用可识别个人的声音；不得根据其产出来创建、训练、蒸馏或改进模型；保留其水印；使用它的作品上注明「Built with Fish Audio」 |
| 乌克兰语重音索引（Ruach Studio 基于 lang-uk 的 ukrainian-word-stress 2.1.0 构建，2.9 百万词形，来自 ULIF 的《Словники України》），附有 NOTICE，采用朗读的固定版本 · 附加 | 朗读的乌克兰语重音 | MIT (lang-uk) |
| 俄语重音索引（Ruach Studio 的，包含 A. A. Zaliznyak《语法词典》（第 6 版，2010 年，基于 gramdict 的数据：2.2 百万词形）的全部词形），附有 NOTICE 和 LICENSE，采用其自己的固定版本 · 附加（自 2.0.8 起） | 朗读的俄语重音 | CC BY-NC 4.0：仅限非商业使用；商业使用需 gramdict 的许可 (human@gramdict.ru) |
| 白俄罗斯语重音索引（Ruach Studio 的，基于白俄罗斯 NLP 社区的 GrammarDB RELEASE-202601，1.26 百万词形），附有 NOTICE 和 LICENSE，采用其自己的固定版本 · 附加（自 2.0.8 起） | 朗读的白俄罗斯语重音 | CC BY-SA 4.0 |
| 用于训练的 YuE2-3B（bf16 或 int8）· 附加 | LoRA 训练室 | CC BY-NC 4.0 |

**页面内**（一个文件，由 `build.sh` 生成）：图标（Font Awesome Free，CC BY 4.0；Lucide，ISC）、标志文字（Montserrat，SIL OFL，以路径形式）和 [abcjs](https://www.abcjs.net/) 6.7（MIT，负责绘制五线谱）都包含在内；YuE2 Studio 的乐谱检查器（Apache-2.0）已移植到其中，lab 则保留原始文件（`lab/abc_tools.py`）。**字体**（默认使用 Raleway、Michroma 和 Liberation Mono；可选 Noto Sans 和 Noto Sans Mono、IBM Plex Sans 和 Mono、Bodoni Moda、Space Grotesk、Roboto、Lato、Unbounded、Tektur 和 Jura；均以 SIL OFL 授权），以及希伯来字母和希腊字母专用字体（David CLM，GPL-2.0 附字体例外；GFS Didot，SIL OFL），由 lab 从 `lab/fonts/` 提供。**钢琴卷帘的乐器**（Alexander Holm 的 Salamander Grand Piano；Frank Wen 的 FluidR3 GM 中的合唱「aah」和人声「ooh」；CC BY 3.0，已缩短并转为单声道）由 lab 从 `lab/sounds/` 提供。页面不从互联网加载任何脚本、样式表或字体。

**可选：** 写作室自带的模型（通过 llama.cpp 的 llama-server 运行 Qwopus3.5-9B，`launcher/extras.sh` 会在显卡有 8 GB 或更多显存时获取并构建），或你自己的聊天服务器（vLLM、LM Studio 或 Ollama）或 OpenRouter（云端，你的密钥）；一个 DAW（上文提到的）；Modartt 的 Pianoteq、Organteq 或 Airteq，用于精修室中重新播放分轨的步骤；`node` 22+（用于 yt-dlp 的 YouTube 和页面测试）和 Chrome 或 Chromium（页面测试）；`flac` 和 `metaflac`（FLAC 测试）；在代理机器上运行 `pip install mcp`（`extras/ruach-mcp.py`）。

## <a id="extras"></a>附加内容

[`extras/`](extras/README.md) 包含我们为自己在工作室上的工作编写并保留的辅助工具，因为工作室的用户很可能也需要它们：长录音的循环查找器（找出“三小时”视频中有多少新内容，并将新部分剪切出来）、为乐器集下载视频音频的下载器、训练集的切片器、计算 YuE2 上 LoRA 秩消耗的计算器、用新种子重新演唱的工作区。[`extras/plugins/`](extras/plugins/README.md) 包含他人制作并提供给工作室的精修室插件，只有在你要求时才会安装：第一个是 Steven Altsman (manchuwook) 的 **Basic Pitch**，一套将分轨转换为 MIDI 的工具。[`extras/debug-receiver/`](extras/debug-receiver/README.md) 是接收从 引擎 → 调试 发送的调试日志的完整接收端，公开出来以便任何人都能看到保留了什么以及如何保留。

**六个声音适配器**，在工作室的 LoRA 训练室中用俄语有声书朗读者的录音训练而成，以它们所承载的声音类型命名（一个男低音、两个次中音（baritenor）、三个女低音），而非以人名命名，已与其样本一同发布在 Hugging Face 上：[goldhub/Ruach_Studio_LoRAs `voices/`](https://huggingface.co/goldhub/Ruach_Studio_LoRAs/tree/main/voices)；乐器适配器（羊角号、杜杜克）就在旁边。

**不提供担保。** 我们在使用它们，而且在这里它们运行正常。它们不属于工作室的一部分，没有人会在你的机器上测试它们，如果其中一个损坏了你的文件，那责任在你。运行前请先阅读。

## <a id="roadmap"></a>路线图

Studio 接下来将走向何方，按照我们制作的顺序排列。日期跟随工作进度，而非日历。

- **2.3.0：在使用中学习工作室。** 导览，面向所有人；影像室里一个镜头可拍两条以上。

问题和拉取请求都会被阅读和回复；路线图会随之调整。

## <a id="what-comes-next"></a>后续内容

### <a id="done"></a>已完成

从十月的 2.0.0-rc2 到 2027 年 1 月 1 日的 2.2.4，每个版本都在 [CHANGELOG.md](CHANGELOG.md) 中有完整记录：带来了什么、修复了什么，以及每个变更的 HERESY 编号。每个版本一行，最新的在前：

- **2.2.4**（2027 年 1 月）：Windows 和 Mac 上的全新安装恢复正常；首次启动只需两个按钮，并为你的显卡给出一条建议；*纯音乐*，一张卡片三种做法；导入自己的分轨；广播台的听众页面全面升级，还有了主持人；修复了许多小毛病。
- **2.2.3**（2026 年 12 月）：广播台，用你自己的歌曲办的电台；影像室的副歌高光片段和*替我拍*；按模型学习时的采样率分离音轨；以及（作为实验）模拟网关、带语音的导览和面向 AMD 显卡的新路径。
- **2.2.2**（2026 年 12 月）：从旧工作室的文件夹找回歌曲，用文字说明即可改写乐谱中选定的小节，训练室里完整的一首歌只占用少得多的显存，以及（作为实验）为你的歌曲全新编曲。
- **2.2.1**（2026 年 12 月）：Auto-EQ 为每个录音生成版本 B，视频上的歌词有五种设计好的外观，以及显存不足时失败的只是那首歌，而不是工作室。
- **2.2.0**（2026 年 12 月）：YuE2-RS-FTW-4.6B v2 成为默认模型，在 NVIDIA 显卡上解码器使用 256 链。
- **2.1.2**（2026 年 12 月）：YuE2-RS-FTW-4.6B 上你自己的 LoRA。
- **2.1.1**（2026 年 12 月）：乐谱在 RTX 50 显卡上重新正确。
- **2.1.0**（2026 年 12 月）：YuE2-RS-FTW-4.6B，我们自己的模型，默认模型。
- **2.1.0-rc3**（2026 年 11 月）：Windows 原生，不再需要 WSL2。
- **2.1.0-rc2**（2026 年 11 月）：安装中包含完整的 YuE2。
- **2.1.0-rc1**（2026 年 11 月）：段落编辑器。
- **2.0.10**（2026 年 11 月）：歌曲遵循你的段落。
- **2.0.9**（2026 年 11 月）：工作室在 Windows 11 和 Apple Silicon 的 Mac 上原生运行（测试版）。
- **2.0.8**（2026 年 11 月）：写作室分成两个世界，井井有条。
- **2.0.7**（2026 年 11 月）：我们自己的解码器，工作室的声音。
- **2.0.6**（2026 年 11 月）：RS-TW 2.0 ×0.75，工作室的默认。
- **2.0.5**（2026 年 11 月）：每个峰值都保持完整。
- **2.0.4**（2026 年 10 月）：DAW 作为音频编辑器。
- **2.0.3**（2026 年 10 月）：声音转 MIDI。
- **2.0.2**（2026 年 10 月）：写作室用完就让出显卡。
- **2.0.1**（2026 年 10 月）：工作室自己的写作室。
- **2.0.0**（2026 年 10 月）：Ruach Studio 自己的微调。
- **2.0.0-pre**（2026 年 10 月）：精修室作为画布。
- **2.0.0-rc8**（2026 年 10 月）：所有权重来自一个仓库。
- **2.0.0-rc7**（2026 年 10 月）：在模型写歌的同时编辑歌曲。
- **2.0.0-rc6**（2026 年 10 月）：画室，接近完工。
- **2.0.0-rc5**（2026 年 10 月）：画室，接近完整。
- **2.0.0-rc4**（2026 年 10 月）：模型一次性转换。
- **2.0.0-rc3**（2026 年 10 月）：写作室的模型及其价格。
- **2.0.0-rc2**（2026 年 10 月）：基于 ggml 0.26.0 的引擎。

### <a id="to-do--after-200"></a>待办 › 2.0.0 之后

2.0.0 就是我们每天用来做自己的歌的工作室。以下是正在路上的较大部分，已计划或推迟到合适时机：

- **希伯来文之外的从右到左语言**（阿拉伯文、乌尔都文）：页面自 2.0.7 起从右到左显示。
- **影像室**（2.3.0）：一个镜头拍摄两条以上，保留最好的一条；一个镜头的最后一帧带入下一个镜头。
- **DAW，更进一步**：自 2.2.0 起置于 *DAW: next features* 之后的内容（在 DAW 内重新演唱一段录音、从你的 DAW 返回的分轨、用 MIDI 键盘弹奏的音符轨、音轨链上的插件）走出实验，以及它的工程在 REAPER 和 Bitwig 中还需经受的考验。
- **朗读，更进一步**：整本书作为一个带章节的文件下载，单独编辑某一部分并将整本书送入精修室；根据上下文带元音朗读希伯来文。
- **Windows 走出测试版，Mac 走出实验**：原生包逐个房间扩展，直到每个房间，包括训练室，都在 Windows 11 和 Apple Silicon 的 Mac 上像在 Linux 上一样运行，并拥有各自的安装程序和原地更新（在 [#1](https://github.com/igrbible/Ruach_Studio/issues/1) 中被请求）。
- 为 REAPER、Waveform 和 Bitwig 提供**原生插件**，等工作室有了自己的用户群之后。

欢迎提交问题和拉取请求：它们会被阅读和回复。

## <a id="standing-on"></a>我们站在谁的肩上

- m-a-p 的 **[YuE2](https://huggingface.co/m-a-p/YuE2-3B)**，模型；m-a-p 的 **SheetSage2** 和 **MERT-v2-FullSong**，从录音写出的乐谱。
- anime-song 的 **[SheetSage2-Refined](https://github.com/anime-song/SheetSage2-Refined)**（CC BY-NC 4.0），Refined 转录器；其 GGUF 权重来自转换器，以及移植自 scragnog 的 **[HOT-Step CPP](https://github.com/scragnog/HOT-Step-CPP)**（MIT）的头部。
- ServeurpersoCom 的 **[yue2.cpp](https://github.com/ServeurpersoCom/yue2.cpp)**，基于 ggml 的 C++ 引擎；本工作室携带它并带有自己的补丁（仅凭上游版本无法运行工作室）。
- **[timoncool 的 yue2.cpp](https://github.com/timoncool/yue2.cpp)**（MIT）：计划乐谱的和弦（源自 Yeufonic）以及计划由此续写的开头（源自 Mothersuperior 的哼唱转歌曲），移植到我们的引擎中。
- SeattleSysop (IronWolve) 的 **[YuE2 Kit](https://github.com/IronWolve/yue2-kit)**，页面和脚本的基础（Apache License 2.0）。
- Spotify 音频智能实验室的 **[Basic Pitch](https://github.com/spotify/basic-pitch)**（Apache-2.0），在 Steven Altsman ([manchuwook](https://github.com/manchuwook)) 为工作室编写并贡献的 **[Basic Pitch 插件](https://github.com/null-angel/ruach-basic-pitch-plugin)** 中（MIT，`extras/plugins/basic-pitch/`）。
- Ostris 的 **[AI-Toolkit](https://github.com/ostris/ai-toolkit)**（MIT）：训练器的 YuE2 代码由此移植，影像室的 MiniMax H3 运行时（`lab/h3rt`）也取自其中。
- **Mothersuperior**：realaudio 分词器头（CC BY-NC 4.0）和 VAE 合并 YuE2-Vae-merge-0.666（Blend，自 2.0.7 起排除）。
- **Qwen2.5-Omni**（聆听者）、**Whisper**（歌词检查）、**BS-Roformer** 和 **htdemucs_ft**（分轨）、**UniverSR**、**Apollo-vocal** 和 **FlashSR**（超分）、**Salamander Grand Piano** 和 **FluidR3 GM**（钢琴卷帘的乐器）、**GTSinger**（CC BY-NC-SA 4.0，第一波（First Wave）声音的训练数据）。
- Qwen 的 **Qwen-Image 2512** 及其 **Lightning**（由 lightx2v 开发，封面的画家）和 **Qwen3-4B**（其提示词）；**[YuE2 Studio](https://github.com/vrgamegirl19/Yue2_Studio)**（Apache-2.0）：页面和 lab 服务使用的乐谱检查器。
- **MiniMax H3** 及其 Qwen3-VL 文本编码器，影像室的动态镜头，以及 ByteDance Seed 的 **SeedVR2**，用于其镜头和画室图片的超分。
- **[Fish Audio Drama 3](https://huggingface.co/fishaudio/drama-3)**（Built with Fish Audio），朗读的声音，运行在 ShugoAI 的 **[audio.cpp](https://github.com/0xShug0/audio.cpp)** 上。
- **[lang-uk](https://lang.org.ua)** 的 **[ukrainian-word-stress](https://github.com/lang-uk/ukrainian-word-stress)**（MIT；其词典由 Oleksiy Syvokon 生成），基于乌克兰国家科学院乌克兰语言信息基金（ULIF）的 **[«Словники України»](https://lcorp.ulif.org.ua/dictua/)**（乌克兰词典）的重音：朗读的乌克兰语重音。
- **Andrey A. Zaliznyak** 的 **«Грамматический словарь русского языка»**（第 6 版，2010 年；版权：**Anna A. Zaliznyak**），由 **[gramdict](https://github.com/gramdict/zalizniak-2010)** 以数据形式发布（CC BY-NC 4.0；校对由 Elena A. Grishina 准备）：朗读的俄语重音，每个形式从其索引展开（自 2.0.8 起）。
- **GrammarDB**，**[白俄罗斯 NLP 社区](https://github.com/Belarus/GrammarDB)** 的白俄罗斯语语法数据库（CC BY-SA 4.0），基于白俄罗斯语主要词典构建：朗读的白俄罗斯语重音（自 2.0.8 起）。
- Culmus 项目（Maxim Iorsh）的 **David CLM** 和 Greek Font Society 的 **GFS Didot**：希伯来字母和希腊字母。
- **[Awesome YUE2](https://github.com/igrbible/Awesome-YUE2)**：我们整理的 YuE2 社区制作的一切的列表（CC0），由我们维护。

每个项目均可从工作室自身的引擎 → 关于链接到。

## <a id="licence"></a>许可证

- **我们编写的内容**（对引擎和页面的补丁、lab 服务、训练室、附加功能、工具、指南）：**GNU Affero General Public License 第 3 版或任何更高版本**（AGPL-3.0-or-later），见 `LICENSE`。可自由使用、研究、修改和传递，且任何传递的副本（无论修改与否）以及任何基于修改副本运行的服务，均须在相同许可证下附带其源代码：任何人都不能将其闭源并作为自己的产品销售。自 2.0.5 起，它附带**许可证第 7 条的附加条款**（`LICENSE-ADDITIONAL-TERMS.md`）：副本或分支须在其界面和 README 中醒目地保留「Based on Ruach Studio by Viktor Zhuromskyy」字样，声明其已被修改，且不得把 Ruach Studio 的名称或标志当作自己的。
- **标志和名称「Ruach Studio」，以及我们随之发布的音频和图片**（示例工作区、LoRA 样本、其艺术作品）：CC BY-NC-ND 4.0，见 `LICENSE-ASSETS.md`。
- 内部的 **yue2.cpp、ggml 和其他 MIT 项目**保留其 MIT 声明；MIT 代码可存在于 AGPL 作品中。Steven Altsman 的 **Basic Pitch 插件**也是如此，它在 MIT 许可证下提供给工作室，其 `LICENSE` 位于 `extras/plugins/basic-pitch/`。我们在 yue2.cpp 中修改和添加的内容，与我们其他内容一样，遵循 AGPL；其中两项修改——双引导和根据歌曲调整的缓存——也以 MIT 许可证提供给所有人，作为 yue2.cpp 的补丁（[build/LICENSE-RUACH.md](build/LICENSE-RUACH.md)）。
- SeattleSysop（IronWolve）的 **YuE2 Kit**，页面和脚本的基础：其原始贡献（脚本、文档、工作室页面的定制、引擎的修改）自 2026 年 10 月 22 日（其提交 5df6eaa）起遵循 **Apache License 2.0**。其许可证文本位于 `LICENSES/yue2-kit-Apache-2.0.txt`，其声明按第 4 条要求逐字保留在 `NOTICE` 中；Apache 2.0 代码可存在于 AGPL-3.0 作品中。
- Studio 附带的**希伯来字体和希腊字体**保留其各自的许可证，见 `LICENSE-ASSETS.md`：Culmus 项目的 David CLM 遵循 GNU General Public License 第 2 版（含字体例外），Greek Font Society 的 GFS Didot 遵循 SIL Open Font License 1.1。
- **模型和数据集**保留其各自的许可证，且部分为非商业性：realaudio 头（CC BY-NC 4.0）、GTSinger（CC BY-NC-SA 4.0），以及 YuE2，其许可证文件写道：*"The YuE2-3B, YuE2-Vae and YuE2-Vae-legacy checkpoint weights are licensed under Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)"*，以及 *"This weight license does not replace separately applicable licenses for code, text tokenization files, evaluation assets or other bundled material."* 该文件针对权重；你对自己创作的歌曲可以做什么，请见下方的[商业用途](#commercial-use)。

## <a id="commercial-use"></a>商业用途

**你作为个人创作的歌曲：可以。** 音乐人、内容创作者或以个人身份行事的个人用户，可以免费使用我们的权重制作歌曲，并可以在流媒体服务和其他商业平台上发布、分发、出售和授权这些歌曲，或向客户提供，并从中获利。你无需获得我们的许可，也无需向我们支付任何费用或版税。这是 m-a-p 在其 [MODEL_LICENSE](https://github.com/multimodal-art-projection/YuE/blob/main/MODEL_LICENSE) 中给予个人创作者针对 YuE2 的许可（章节「Individual creator permission and academic use」，2026 年 9 月 16 日；其 Hugging Face 仓库中的 LICENSE 文件未包含此许可，GitHub 上的则包含），我们对我们发布的模型保留同样的许可：YuE2-RS-FTW-4.6B、RS 微调以及 VAE-RS 解码器，均按其各自的许可。所有 LoRA 适配器均不在此许可范围内，由适配器合成的合并模型也不在其中：包括 [Ruach_Studio_LoRAs](https://huggingface.co/goldhub/Ruach_Studio_LoRAs) 中针对 3B 的示例（杜杜克、羊角号、一种风格、一个人声和六个声音，每个声音基于一位有声书朗读者训练）、Ruach_Studio_Models_v2 的 `loras/` 中的相同适配器，以及 [YuE2-3B-Ruach_Studio-IRA-Merge](https://huggingface.co/goldhub/YuE2-3B-Ruach_Studio-IRA-Merge) 的 IRA 和 IRAE 合并模型。我们不授予使用它们制作的歌曲的销售许可。

**公司或组织** 需要获得商业用途的授权：针对 YuE2 需从 m-a-p 获得（[他们的联系方式](https://github.com/multimodal-art-projection/YuE#contact)），针对我们的权重需从我们这里获得：请通过 [GitHub Discussions](https://github.com/igrbible/Ruach_Studio/discussions) 或 Hugging Face 上模型仓库的社区选项卡联系我们。

**权重仍受其许可约束。** 该许可针对的是歌曲，而非文件：CC BY-NC-SA 4.0 仍约束 YuE2-RS-FTW-4.6B 和 RS 微调，CC BY-NC 4.0 约束 VAE-RS 解码器和我们的 LoRA。不得出售或商业性再分发权重；分享时需署名，若许可要求相同方式共享则需遵守。

**工作室中其他作者的模型保留各自的条款**，我们的许可和 m-a-p 的许可均不涵盖它们。其中一些本身即为非商业性：Kit 的 LoRA 库（Mothersuperior 的 Instrumental and Real audio、sv-billie、DreamPop v2、J-pop：CC BY-NC 4.0）、从录音生成乐谱的 SheetSage2（CC BY-NC 4.0）、声音超分包中的 Apollo-vocal（CC BY-NC-SA 4.0）、画室中的 Qwen-Image 2.1（不可商用），以及朗读的声音 Fish Audio Drama 3，按其自己的许可。在出售使用了其中某个模型的歌曲之前，请阅读该模型的条款：[依赖项](https://github.com/igrbible/Ruach_Studio#dependencies) 表格列出了各项许可。

**负责任的使用。** 如 m-a-p 的条款所述，该许可仅适用于负责任的使用：不得用于非法、有害或欺骗性目的，不得欺诈、骚扰或欺骗性冒充。你需对你的输入和歌曲负责，并确保它们所需的任何权利和同意。我们仅授予我们有权授予的部分：不涉及他人材料中的任何内容，也不涉及你使用的我们之外的其他作者的模型，其 LoRA、超分模型等保留各自的条款。

**署名** 欢迎但从不要求：模型名称、「Ruach Studio」或 #YuE2 标签。

这不是法律建议。对于非常重要的发行，请咨询你所在地的律师。

## <a id="talk-to-us"></a>与我们交流

欢迎在 Ruach Studio 的 [GitHub Discussions](https://github.com/igrbible/Ruach_Studio/discussions) 中提出你的问题、想法和你制作的歌曲。

| 渠道 | 用途 |
|---|---|
| [Q&A](https://github.com/igrbible/Ruach_Studio/discussions/categories/q-a) | 关于模型和工作室的问题，包括商业用途 |
| [Ideas](https://github.com/igrbible/Ruach_Studio/discussions/categories/ideas) | 模型和工作室接下来该做什么 |
| [Show and tell](https://github.com/igrbible/Ruach_Studio/discussions/categories/show-and-tell) | 你制作的歌曲 |
| [Announcements](https://github.com/igrbible/Ruach_Studio/discussions/categories/announcements) | 发布和新闻 |
| [The Studio in your language (#38)](https://github.com/igrbible/Ruach_Studio/discussions/38) | 帮助我们检查翻译 |
| [Ruach Studio on Hugging Face](https://huggingface.co/goldhub) | 每个模型的社区选项卡：其卡片和文件 |

**支持。** 无论有没有捐助，工作室及其模型始终免费；[捐助](https://buy.stripe.com/cNi4gz39t2R77bT6ey67S02) 会变成 GPU 时长和新的模型，但它不是购买权重的付款，也不是权重的许可。[十三种语言的相同内容](DONATE.md)。

## <a id="a-little-story"></a>一个小故事

Ruach Studio 的作者 Viktor Zhuromskyy 发布它并不是为了炒作。他是为自己做的。在付费套餐上和 Suno 折腾了半年多，又四处寻找值得投入的模型（ACE-Step、MiniMax 等）之后，他决定在自己的机器上搭建一个属于自己的音频工作室。他选定了 YuE2：在所有开放模型中，它最划算，也最精致。

他没有随便拼凑一个能跑就行的工作室，而是按自己的方式来做，因为他的工作也是他自己的：他的译本、他的逐行对照文本，还有许多别的。他尽可能多地装进其中，把界面打磨到力所能及的极致，让用这个工作室工作不再是在拐杖和坑洼之间胡乱点击，而是真正高效的事。

*故事就是这样。现在，这个工作室也是你的了。*

<details><summary>Русский</summary>

#### Маленькая история

Виктор Журомский, автор Ruach Studio, публикует её не ради хайпа. Он делал её для себя. После более чем полугода мучений с Suno на платных тарифах и поисков достойной модели (ACE-Step, MiniMax и другие) он взялся построить собственную аудиостудию, на своей машине. Выбор пал на YuE2: из всех открытых моделей она самая рентабельная и самая изысканная.

Студию он делал не тяп-ляп, лишь бы как-то шло, а в своём стиле, потому что и труд у него свой: собственные переводы, подстрочники и многое другое. Он постарался вместить в неё максимум, отполировать интерфейс до блеска и сделать творчество в Студии не тыканьем и кликаньем среди костылей и ям, а по-настоящему продуктивным.

*Вот и вся история. Теперь эта Студия и ваша.*

</details>
<details><summary>Українська</summary>

#### Маленька історія

Віктор Журомський, автор Ruach Studio, публікує її не заради хайпу. Він творив її для себе. Після понад пів року мук із Suno на платних тарифах і пошуків гідної моделі (ACE-Step, MiniMax та інші) він узявся збудувати власну аудіостудію, на своїй машині. Вибір упав на YuE2: з усіх відкритих моделей вона найвигідніша й найвишуканіша.

Студію він творив не абияк, аби лиш працювало, а у своєму стилі, бо й праця в нього своя: власні переклади, підрядники та багато іншого. Він намагався вмістити в неї максимум, відшліфувати інтерфейс до блиску, щоб творчість у Студії була не тицянням і клацанням серед милиць і ям, а справді продуктивною.

*Ось і вся історія. Тепер ця Студія і ваша.*

</details>
<details><summary>Беларуская</summary>

#### Маленькая гісторыя

Віктар Журомскі, аўтар Ruach Studio, публікуе яе не дзеля хайпу. Ён ствараў яе для сябе. Пасля больш як паўгода пакут з Suno на платных тарыфах і пошукаў годнай мадэлі (ACE-Step, MiniMax і іншыя) ён узяўся пабудаваць уласную аўдыястудыю, на сваёй машыне. Выбар упаў на YuE2: з усіх адкрытых мадэляў яна самая выгадная і самая вытанчаная.

Студыю ён ствараў не абы-як, абы працавала, а ў сваім стылі, бо і праца ў яго свая: уласныя пераклады, падрадкоўнікі і шмат іншага. Ён стараўся змясціць у яе максімум, адшліфаваць інтэрфейс да бляску, каб творчасць у Студыі была не тыцканнем і клікамі сярод мыліц і ям, а сапраўды прадуктыўнай.

*Вось і ўся гісторыя. Цяпер гэтая Студыя і ваша.*

</details>
<details><summary>Ελληνικά</summary>

#### Μια μικρή ιστορία

Ο Viktor Zhuromskyy, ο δημιουργός του Ruach Studio, δεν το δημοσιεύει για εντυπωσιασμό. Το έφτιαξε για τον εαυτό του. Ύστερα από περισσότερους από έξι μήνες ταλαιπωρίας με το Suno σε πληρωμένα πακέτα, και αναζήτησης ενός μοντέλου που να αξίζει (ACE-Step, MiniMax και άλλα), αποφάσισε να φτιάξει ένα δικό του στούντιο ήχου, στο δικό του μηχάνημα. Κατέληξε στο YuE2: από όλα τα ανοιχτά μοντέλα είναι το πιο συμφέρον και το πιο εκλεπτυσμένο.

Δεν έστησε το Στούντιο πρόχειρα, απλώς για να δουλεύει. Το έφτιαξε με το δικό του ύφος, γιατί και η δουλειά του είναι δική του: οι μεταφράσεις του, τα διάστιχα κείμενά του και πολλά άλλα. Προσπάθησε να χωρέσει σε αυτό όσο περισσότερα γινόταν, να γυαλίσει το περιβάλλον εργασίας ως την τελευταία λεπτομέρεια και να κάνει τη δουλειά μαζί του όχι άσκοπα κλικ ανάμεσα σε δεκανίκια και λακκούβες, αλλά κάτι πραγματικά παραγωγικό.

*Αυτή είναι όλη η ιστορία. Τώρα το Στούντιο είναι και δικό σας.*

</details>
<details><summary>Español</summary>

#### Una pequeña historia

Viktor Zhuromskyy, el autor de Ruach Studio, no lo publica para llamar la atención. Lo hizo para sí mismo. Tras más de medio año de sufrir con Suno en planes de pago y de buscar un modelo que mereciera la pena (ACE-Step, MiniMax y otros), se propuso construir su propio estudio de audio, en su propia máquina. Se quedó con YuE2: de todos los modelos abiertos, es el más rentable y el más refinado.

No montó el Estudio de cualquier manera, solo para que funcionara. Lo hizo a su estilo, porque su trabajo también es suyo: sus traducciones, sus textos interlineales y mucho más. Procuró meter en él todo lo posible, pulir la interfaz hasta el último detalle y hacer que trabajar con el Estudio no sea dar clics a ciegas entre muletas y baches, sino algo de verdad productivo.

*Esa es toda la historia. Ahora el Estudio también es tuyo.*

</details>
<details><summary>Italiano</summary>

#### Una piccola storia

Viktor Zhuromskyy, l'autore di Ruach Studio, non lo pubblica per fare clamore. Lo ha costruito per sé. Dopo più di sei mesi di tormenti con Suno sui piani a pagamento, e di ricerche di un modello all'altezza (ACE-Step, MiniMax e altri), ha deciso di crearsi uno studio audio tutto suo, sulla sua macchina. La scelta è caduta su YuE2: fra tutti i modelli aperti è il più conveniente e il più raffinato.

Non ha messo insieme lo Studio alla buona, giusto perché funzionasse. Lo ha fatto a modo suo, perché anche il suo lavoro è suo: le sue traduzioni, i suoi testi interlineari e molto altro. Ha cercato di farci stare il massimo, di rifinire l'interfaccia fino all'ultimo dettaglio e di rendere il lavoro con lo Studio non un cliccare a vuoto tra stampelle e buche, ma qualcosa di davvero produttivo.

*Questa è tutta la storia. Ora lo Studio è anche tuo.*

</details>
<details><summary>Français</summary>

#### Une petite histoire

Viktor Zhuromskyy, l'auteur de Ruach Studio, ne le publie pas pour faire parler de lui. Il l'a fait pour lui-même. Après plus de six mois à se débattre avec Suno sur des formules payantes, et à chercher un modèle qui en vaille la peine (ACE-Step, MiniMax et d'autres), il s'est mis à construire son propre studio audio, sur sa propre machine. Son choix s'est arrêté sur YuE2 : de tous les modèles ouverts, c'est le plus rentable et le plus raffiné.

Il n'a pas bricolé le Studio à la va-vite, juste pour avoir quelque chose qui tourne. Il l'a fait à sa manière, parce que son travail est le sien : ses traductions, ses textes interlinéaires et bien plus encore. Il y a fait entrer tout ce qu'il a pu, a poli l'interface aussi loin qu'il a pu, et a fait du travail avec le Studio non pas un tâtonnement de clics entre béquilles et nids-de-poule, mais quelque chose de vraiment productif.

*Voilà toute l'histoire. Maintenant, le Studio est aussi à toi.*

</details>
<details><summary>Português</summary>

#### Uma pequena história

Viktor Zhuromskyy, o autor do Ruach Studio, não o publica pelo hype. Ele o fez para si mesmo. Depois de mais de meio ano sofrendo com o Suno em planos pagos, e procurando um modelo que valesse a pena (ACE-Step, MiniMax e outros), ele decidiu construir o seu próprio estúdio de áudio, na sua própria máquina. A escolha caiu no YuE2: de todos os modelos abertos, é o de melhor custo-benefício e o mais refinado.

Ele não montou o Estúdio de qualquer jeito, só para ter algo que rodasse. Fez do seu jeito, porque o trabalho dele é dele: as suas traduções, os seus textos interlineares e muito mais. Colocou nele o máximo que pôde, poliu a interface até onde pôde e fez do trabalho com o Estúdio não um cutucar e clicar entre muletas e buracos, mas algo de fato produtivo.

*Essa é a história toda. Agora o Estúdio também é seu.*

</details>
<details><summary>Deutsch</summary>

#### Eine kleine Geschichte

Viktor Zhuromskyy, der Autor von Ruach Studio, veröffentlicht es nicht für den Hype. Er hat es für sich selbst gemacht. Nach mehr als einem halben Jahr Mühe mit Suno in bezahlten Tarifen und der Suche nach einem Modell, mit dem sich arbeiten lässt (ACE-Step, MiniMax und andere), machte er sich daran, ein eigenes Audiostudio zu bauen, auf seiner eigenen Maschine. Die Wahl fiel auf YuE2: von allen offenen Modellen das lohnendste und das ausgefeilteste.

Er hat das Studio nicht zusammengeschustert, nur damit irgendetwas läuft. Er hat es auf seine Art gebaut, denn seine Arbeit ist seine eigene: seine Übersetzungen, seine Interlinearübersetzungen und vieles mehr. Er hat so viel hineingepackt, wie er konnte, die Oberfläche poliert, so weit er konnte, und die Arbeit damit nicht zu einem Stochern und Klicken zwischen Krücken und Schlaglöchern gemacht, sondern zu etwas wirklich Produktivem.

*Das ist die ganze Geschichte. Jetzt ist das Studio auch deins.*

</details>
<details><summary>日本語</summary>

#### ちょっとした話

Ruach Studio の作者 Viktor Zhuromskyy は、話題づくりのためにこれを公開しているのではありません。自分のために作ったのです。有料プランで Suno と半年以上格闘し、取り組むに値するモデルを探し回った末に（ACE-Step、MiniMax ほか）、彼は自分のマシンの上に自分だけのオーディオスタジオを作ろうと決めました。選んだのは YuE2 でした。オープンなモデルの中で、最も割に合い、最も洗練されているからです。

彼は、とりあえず動けばいいという作り方はしませんでした。自分の流儀で作りました。彼の仕事は彼自身のものだからです：自身の翻訳、行間対訳のテキスト、そのほか多くのもの。詰め込めるだけ詰め込み、磨けるだけインターフェースを磨き、スタジオでの作業を、松葉杖と穴ぼこの間を手探りでクリックすることではなく、本当に生産的なものにしました。

*話はこれで全部です。これからは、このスタジオはあなたのものでもあります。*

</details>
<details><summary>English</summary>

#### A Little Story

Viktor Zhuromskyy, the author of Ruach Studio, does not publish it for the hype. He made it for himself. After more than half a year of struggling with Suno on paid plans, and of searching for a model worth working with (ACE-Step, MiniMax and others), he set out to build an audio studio of his own, on his own machine. He settled on YuE2: of all the open models, it is the best value and the most refined.

He did not knock the Studio together just to have something that runs. He built it his own way, because his work is his own: his translations, his interlinear texts and much more. He fit into it as much as he could, polished the interface as far as he could, and made working with it not poking and clicking among crutches and potholes, but as productive as it can be.

*That is the whole story. Now the Studio is yours as well.*

</details>

---

<p align="left"><b>P.S.</b><br><br>
<b>还有很多事情可以做，但时间有限，而且时间很宝贵。</b><br>
<b>我们把 YuE2 的一切都打磨到了极致光亮，但这颗钻石仍像一块带缺口的石头。</b><br>
<b>只要时间允许，我们会继续。会继续打磨这块令人惊叹而珍贵的 FOSS 瑰宝。</b><br>
<b>但无法保证，开源理念的这份宝藏在没有你的未来也能臻于完美。</b></p>
