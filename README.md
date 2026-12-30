# 2027 跨年粒子 · 告别过往，奔赴 2027

粉紫数字雨 + 彩色粒子爱心 + 3/2/1 倒计时 + 祝福语粒子聚散。

## 在线预览

打开仓库的 GitHub Pages 链接，或下载 `index.html` 直接在浏览器运行（浏览器版与 Python 版效果一致）。

## 本地运行 Python 版

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python newYear1.py
```

按键：`空格` 暂停/继续 · `R` 重播 · `ESC` 退出。

导出预览图与动图：

```bash
python newYear1.py --preview preview
```

## 效果说明

- 1800 个暖色彩色粒子从中心喷泉散射，沿二次贝塞尔弧线减速落位成空心爱心。
- 成形后带双频心跳胀缩、细微抖动、蒸发重生；220 个中心引力粒子螺旋内收。
- 4400 个白色粒子构成倒计时和祝福语，数字雨作为背景。
