CsvDoctor v0.3.0 - CSV / Excel 数据体检桌面工具

快速开始
  双击 CsvDoctor.cmd，在独立窗口打开；把 CSV / Excel 文件拖进去（可多选），或点「选择文件」。
  点「载入示例脏数据」或「载入示例 Excel」可立即查看体检效果。
  多文件时，上方列表显示每个文件的健康分与问题计数，点击任意一行切换下方详情。
  「导出 JSON 报告」：单文件导出该文件报告；多文件导出含汇总的批量报告。

能力
  支持 .csv / .tsv / .txt / .xlsx / .xlsm（Excel 默认读取第一张工作表）。
  自动识别 UTF-8 / UTF-8 BOM / GB18030 编码与逗号、分号、制表符、竖线分隔符。
  检查表头空列/重名/空格，行级列数不符/空行/重复行，列级类型混用/负值/IQR 离群/日期倒序/高缺失率/首尾空格。
  输出健康分、问题清单（含行号）、列概览，可导出 JSON 报告。

隐私与权限
  全本地计算，只读源文件，不上传、不修改、不写注册表或自启项。
  需要本机已安装 Microsoft Edge（Excel 解压需支持 deflate-raw 的新版 Edge），以 App 模式打开独立无地址栏窗口。
  当前形态为本地桌面应用（便携包），非原生编译 exe。

限制
  不支持旧版 .xls（请先另存为 .xlsx）；桌面版暂不支持指定 Excel 工作表（CLI 支持 --sheet）。

命令行版
  上级目录 csvdoctor.py：python csvdoctor.py a.csv b.xlsx 目录/ [--json out.json] [--sheet 表名] [--fail-on error|warn|never]

重建图标
  python build_icon.py
