# 老街印局 · 老街文创图案设计助手

[SQLite 数据库版启动与数据说明](DATABASE.md)

SAIG #22。输入街区或自拟主题，比较画报、纹样和纪念章构图，制作明信片、帆布袋和冰箱贴。可调整净尺寸、出血与安全边，预览样机并导出矢量图、印刷 PDF、等比校样和素材来源表。

## 本机启动

建议使用 Windows x64、Python 3.14 或 3.12。在仓库根目录打开 PowerShell。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\start.cmd
~~~

首次安装依赖需要访问 Python 包索引。之后可双击 start.cmd 离线运行。其他系统安装相同依赖后，在虚拟环境执行 <code>python -B -X utf8 app/server.py --offline</code>。默认监听 127.0.0.1 的 8222 端口，冲突时按 100 递增。按终端列出的实际地址访问，用 Ctrl+C 停止。

## 试做与复验

1. 输入“小猫吃热干面”，选择「出稿」，在三稿对比中选择一个方向。
2. 在「立体样机」检查产品预览，修改出血或题签，导出九稿 ZIP。印刷前应与印厂复核材质、刀模和色彩。
3. 使用 <code>python inspect_pdf.py 文件名.pdf</code> 独立复核裁切与出血框。运行 <code>.\.venv\Scripts\python.exe -B -X utf8 测试/test_print.py</code> 验证排印和打包。原始生成图仅作内部复核，公开版跳过依赖该原件的交接测试。

## 公开范围与来源

- 默认无需账号。程序自绘建筑和题材图形，四份 AI 辅助示例保留可编辑的矢量路径与题材出处，省略原始图片。仅对获准公开的主题使用可选模型。需在启动进程中配置自己的 SAIG_API_KEY 或 SAIG_IMAGE_KEY，直接运行 app/server.py 且不带 --offline，页面需再次确认。模型服务受外部权限限制。
- 本机生成的原件和日志存放在 runtime 下。请勿将个人作品、授权配置或日志提交到仓库。
- [样机生成脚本与方法](样机建模/复刻说明.md)包含 Blender 程序建模流程。六组预渲染贴图随仓库提供，应用运行无需安装 Blender。导出时检查贴图清单，未打包建模中间文件。
- Noto Serif SC 可变字体遵循 [SIL OFL 1.1](app/fonts/OFL.txt)。[VTracer](https://github.com/visioncortex/vtracer) 的许可见 [VTracer-LICENSE.txt](app/VTracer-LICENSE.txt)。sRGB 配置由 LittleCMS 生成。其他依赖按各自许可使用。
