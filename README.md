# 别摸鱼啦

创作者：@真界realworld

Windows 桌宠专注计时器。选择 Doro 或咕嘎后，点击「检测摄像头」。程序短暂读取一帧并释放设备，只列出能读取画面的编号和设备名。选择设备再点「开始监督」。直接点「开始监督」也会自动检测，只有一个可用设备时直接启动。插拔设备后可以重新检测。也可以先用「演示动作与声音」预览动画，无需开启摄像头。

## 使用

- 拖动桌宠移动，右键或双击返回设置并暂停。
- 收起预览会继续计时。关闭摄像头会停止识别和计时，桌宠会歪头问「人呢？」。手动点击「关闭摄像头」会立即播放一次该角色的离开提示音，沿用声音开关和选定音频。收起预览、返回设置和退出时不播放。
- 「显示轨迹」展示人脸框、五个关键点和近期鼻尖轨迹。左上角显示即时判断，计时器使用持续达到阈值后的状态。
- 默认正视 2 秒、偏头 5 秒、人脸和人体同时缺失 8 秒后切换状态。走神或离开后各等 60 秒提示一次，判定和提醒时间可以分别设置。
- 首次使用依次点「校准正视」和「校准低头」，分别自然看屏幕中央和低头看手机约 3 秒。校准期间暂停计时。每个摄像头编号独立保存基准值，重新校准正视后需要重做低头校准。程序结合鼻尖在眼口之间的位置、眼睛在脸框中的高度和相对于正视的下移量判断低头。预览显示「低头」后，持续达到走神判定时长才会切换计时。
- 桌宠在判定和延迟阶段分别显示剩余秒数。未设置音频时会播放内置提示音，提醒延迟填 0 可以在确认时立即响。播放失败和静音都会显示相应提示。同一段走神或离开只提醒一次。确认专注或离开后再进入走神，重新计算走神提醒延时。默认声音为角色原声。走神时 Doro 连喊 1.22 秒，咕嘎连喊 1.44 秒。离开时分别为 0.78 和 0.71 秒的疑问声。
- 无人脸时，presence.py 调用 [PP-HumanSeg](https://github.com/opencv/opencv_zoo/tree/main/models/human_segmentation_pphumanseg) 检测画面中央的人体。人还在时暂按走神处理。person.onnx 对应 2023mar 浮点模型，许可证见 LICENSE-PPHumanSeg.txt。
- 先选 Doro 或咕嘎，再点「设置提示音」，为该角色分别选择走神和离开的 MP3、WAV、FLAC 或 OGG，可试听，也可以切换到「角色原声」或「电子音」。自选音频只保存路径，每次最多播放 10 秒。缺失时使用默认提示音。解码依赖 miniaudio。
- 头部朝向仅用于估计专注状态。遮挡、低头看书、光照不足或多人入镜会影响判断。程序按面积最大的人脸计算。
- 不保存摄像头画面。当天统计和设置保存在 `%LOCALAPPDATA%\MoyuTimer\today.json`。请避免同时运行多个版本。

## 开发与打包

使用 Windows x64 和带 Tk 的 Python 3.10。在项目根目录打开 PowerShell。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe main.py --test smoke.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm moyu.spec
```

生成的单文件程序位于 `dist\别摸鱼啦.exe`。模拟测试成功时会写入内容为 OK 的 smoke.txt，不使用真实摄像头。

## 离线性能测试

用同一 Python 环境安装 psutil 后，在项目目录运行以下命令。

```powershell
.\.venv\Scripts\python.exe -m pip install psutil
.\.venv\Scripts\python.exe measure.py .\dist\别摸鱼啦.exe .\build\perf.json
```

测试约 46 秒。用自带角色图和空画面代替摄像头，实际运行人脸和人体模型。窗口透明、静音，不读写用户统计。输出 start 是启动秒数，size 是文件字节数。每个场景数组依次是整机 CPU 占比（%）、平均工作集、采样峰值工作集和平均私有提交量（后三项均为 MiB）。模拟结果不含实际摄像头驱动和屏幕合成的额外开销。

## 文件说明

- style.py 定义角色卡片、统计区和按钮。main.py 管理窗口、设置和计时刷新。panel.py 绘制实时预览和轨迹。
- core.py 包含状态判定、计时、音效和本地人脸检测。face.onnx 来自 OpenCV Zoo 的 YuNet，许可见 LICENSE-YuNet.txt。
- pet.py 使用 poses 中的八张生成图表现专注、走神、离开和暂停。0–2 为 Doro，3–5 为咕嘎，6 和 7 分别是两只桌宠的疑问表情。正在判断和暂停使用同一疑问表情，仅关摄像头时显示「人呢？」。
- voices 目录包含从用户视频中分离的角色原声，单声道 PCM WAV，44.1 kHz。文件名前缀 doro 和 guga 代表角色，后缀 distracted 和 away 分别对应走神与离开。个人选择的音频和原视频不入库。
- moyu.spec 指定打包资源和图标。更新角色时同步检查桌宠、选择页和演示模式。
