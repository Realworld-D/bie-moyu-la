# 别摸鱼啦

Windows 桌宠专注计时器。选择 Doro 或咕嘎后，点击「开始监督」即可开始本地识别。也可以先用「演示动作与声音」预览动画，无需开启摄像头。

## 使用

- 拖动桌宠移动，右键或双击返回设置并暂停。
- 收起预览会继续计时。关闭摄像头会停止识别和计时。
- 「显示轨迹」展示人脸框、五个关键点和近期鼻尖轨迹。左上角显示即时判断，计时器使用持续达到阈值后的状态。
- 默认正视 2 秒、偏头 5 秒、未检测到人脸 8 秒后切换状态。走神或离开后各等 60 秒提示一次，判定和提醒时间可以分别设置。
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

## 文件说明

- main.py 管理窗口、设置和计时刷新。panel.py 绘制实时预览和轨迹。
- core.py 包含状态判定、计时、音效和本地人脸检测。face.onnx 来自 OpenCV Zoo 的 YuNet，许可见 LICENSE-YuNet.txt。
- pet.py 播放 roles 下的透明帧。文件名前缀 0 对应 Doro，1 对应咕嘎。动画从用户提供的视频提取，原视频未入库。离开状态使用闭眼帧加轻微起伏效果。
- moyu.spec 指定打包资源和图标。更新角色时同步检查桌宠、选择页和演示模式。

