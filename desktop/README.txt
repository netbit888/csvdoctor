CsvDoctor v0.2.0 - CSV 数据体检桌面工具

快速开始
  双击 CsvDoctor.cmd，在独立窗口打开；把 CSV 拖进去，或点「选择 CSV 文件」。
  点「载入示例脏数据」可立即查看体检效果。

能力
  自动识别 UTF-8 / UTF-8 BOM / GB18030 编码与逗号、分号、制表符、竖线分隔符。
  检查表头空列/重名/空格，行级列数不符/空行/重复行，列级类型混用/负值/IQR 离群/日期倒序/高缺失率/首尾空格。
  输出健康分、问题清单（含行号）、列概览，可导出 JSON 报告。

隐私与权限
  全本地计算，只读源文件，不上传、不修改、不写注册表或自启项。
  需要本机已安装 Microsoft Edge，以 App 模式打开独立无地址栏窗口。
  当前形态为本地桌面应用（便携包），非原生编译 exe。

命令行版
  上级目录 csvdoctor.py：python csvdoctor.py data.csv [--json out.json] [--fail-on error|warn|never]

重建图标
  python build_icon.py
