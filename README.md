# CsvDoctor

零依赖 CSV 数据体检工具：命令行 + Windows 桌面应用。自动识别编码与分隔符，检查表头、行结构、类型、缺失与异常值，输出健康分、问题清单（含行号）、列概览和 JSON 报告。全本地只读处理，不上传、不修改源文件。

## 桌面版（Windows）

从 Releases 下载任一形式：

- **安装器** `CsvDoctor-Setup-0.2.0.exe`：免管理员权限，默认安装到 `%LOCALAPPDATA%\CsvDoctor`，创建桌面/开始菜单入口与卸载程序。
- **便携包** `CsvDoctor-portable-v0.2.0.zip`：解压后双击 `CsvDoctor.cmd`，无需安装。

把 CSV 拖进窗口，或点「选择 CSV 文件」；点「载入示例脏数据」可立即查看效果；「导出 JSON 报告」保存机读结果。

桌面版以 Microsoft Edge App 模式打开独立无地址栏窗口，需要本机已安装 Edge。计算全部在本地浏览器内完成。

## 命令行版

```bash
python csvdoctor.py data.csv                     # 终端报告
python csvdoctor.py data.csv --json report.json  # 机读报告，可接 CI
python csvdoctor.py data.csv --fail-on warn      # 达到 WARN 返回退出码 1
python csvdoctor.py --demo                       # 内置脏数据演示
python -m unittest test_csvdoctor.py             # 6 项单元测试
```

仅依赖 Python 3 标准库。

## 检查项

- 编码（UTF-8 / UTF-8 BOM / GB18030）与分隔符（`,` `;` `\t` `|`）自动识别
- 表头：空列名、重复列名、列名首尾空格
- 行级：列数不符、全空行、完全重复行
- 列级：类型推断、数值混用文本、负值、IQR 离群值、日期列倒序、高缺失率（≥30%）、单元格首尾空格
- 输出：健康分（0–100）、ERROR/WARN/INFO 计数、问题定位行号、列概览表

## 构建

```bash
python desktop/build_icon.py                      # 生成多尺寸 ICO / PNG 图标
python desktop/generate_shortcut.py               # 生成桌面 .lnk 快捷方式
"C:/Program Files (x86)/Inno Setup 6/ISCC.exe" desktop/installer.iss
```

## 隐私与权限

只读源文件；不联网、不写注册表、不设开机自启。桌面版与 CLI 版共享同一套检查规则。

## 文档

- [发布说明](RELEASE_NOTES.md)（v0.2.0，含安装方式与 SHA256）
- [更新日志](CHANGELOG.md)

## License

MIT
