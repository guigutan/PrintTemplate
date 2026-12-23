# 通用标签模板规范

版本：1.0.0-draft.1 · 状态：评审草案 · 更新：2026-12-22

本规范定义以 JSON 为载体的通用标签交换格式。应用程序、打印服务与模板设计器按同一份模板和输入数据生成标签，可用于不同业务系统与打印场景。本文中的“必须”是互操作要求，“应”是推荐，“可”是可选能力。本草案尚未经过多引擎实机一致性认证。

## 00 / 全部能力总览

先看本章了解完整范围，再按链接查看字段约束与具体用法。下列清单列出本版全部元素类型、表达式能力和主要字段，不代表所有字段都必填；必填项、默认值与限制以后文详解为准。

### 模板由哪些部分组成

| 部分 | 全部字段 | 详细说明 |
| --- | --- | --- |
| 模板基本信息 | version、name、unit、extensions | [顶层字段](#03--顶层字段) |
| 画布 canvas | width、height | [坐标与渲染](#04--坐标字体与渲染) |
| 元素列表 elements | text、line、rect、qrcode、barcode、image 六种元素 | [元素通用字段](#05--元素通用字段) |

### 全部元素类型与属性一览

所有元素共有：`id`、`type`、`visible`、`rotation`。下面列出各类型的专用属性；几何与编码选项为静态值，只有 content、visible 允许表达式。

| 元素类型 | 用途 | 全部专用属性 | 详细说明 |
| --- | --- | --- | --- |
| text | 固定文字、变量文字、多行文本 | x、y、width、height、content、fontFamily、fontSize、bold、align、wrap、lineHeight、overflow | [文本属性与排版](#06--文本-text) |
| line | 横线、竖线、斜线 | startX、startY、endX、endY、lineWidth、lineStyle | [直线属性](#07--直线与矩形) |
| rect | 无填充矩形边框 | x、y、width、height、lineWidth、lineStyle | [矩形属性](#07--直线与矩形) |
| qrcode | QR Code Model 2 二维码 | x、y、size、content、errorCorrection、quietZoneModules | [二维码属性与编码](#08--二维码-qrcode) |
| barcode | Code 128 B 一维条码 | x、y、width、height、content、format、quietZoneModules | [条码属性与编码](#09--条码-barcode) |
| image | 标志、图标、固定插图 | x、y、width、height、src、fit、threshold | [图片属性与处理](#10--图片-image) |

### 全部表达式能力一览

表达式分为变量、字面量、比较、函数和模板插值；只开放下面这些能力。完整语法见 [表达式语法与求值](#11--表达式语法与求值)，每个函数的参数和行为见 [函数表](#12--函数表)。

| 能力 | 全部形式 | 用途 |
| --- | --- | --- |
| 变量读取 | SN、ItemCode 等业务字段；Order.CustomerName 等点路径 | 从调用方传入的数据对象取值；字段名由业务定义 |
| 字面量 | JSON 字符串、数字、true、false、null | 在表达式内写固定值 |
| 比较运算符 | ==、!=、>、>=、<、<= | 判断相等或数字大小 |
| 函数组合 | 函数调用、逗号分隔参数、括号、嵌套调用 | 组合数据处理与判断 |
| 模板插值 | `${...}`；允许多个表达式与固定文本混排 | 生成 content，或整体返回 visible 布尔值 |
| 字面转义 | `$${` | 输出普通字符 `${` |

### 全部函数清单

| 分类 | 全部函数 | 典型用途 | 详细说明 |
| --- | --- | --- | --- |
| 字符串截取 | substr、left、right、mid、ellipsis | 编码截取、名称截断与省略 | [函数用法](#12--函数表) |
| 字符串处理 | concat、trim、replace、upper、lower | 拼接、去空白、替换、ASCII 大小写 | [函数用法](#12--函数表) |
| 条件与空值 | if、isBlank、not | 内容兜底、条件显示、布尔取反 | [函数用法](#12--函数表) |
| 比较函数 | eq、ne、gt、gte、lt、lte | 严格相等比较与数字大小比较 | [函数用法](#12--函数表) |
| 数值处理 | num、round、floor、ceil、sum、formatNumber | 转数字、舍入、取整、求和、格式化 | [函数用法](#12--函数表) |
| 日期时间 | formatDate、dateAdd、now | 当前时间、日期输出与偏移 | [函数用法](#12--函数表) |
| 标签辅助 | barPad | 向左补字符，保留前导零 | [函数用法](#12--函数表) |

### 其他约束总览

| 分类 | 本版约定概览 | 详细说明 |
| --- | --- | --- |
| 文件与版本 | UTF-8 JSON、version=1.0、拒绝未知字段 | [顶层字段](#03--顶层字段) |
| 几何与字体 | 毫米、左上角原点、固定字体文件、四种直角旋转 | [坐标与渲染](#04--坐标字体与渲染) |
| 错误与安全 | 错误码、资源限制、白名单求值、禁止任意脚本 | [校验、安全与错误](#13--校验安全与错误) |
| 暂不支持 | 表格、循环、富文本、远程资源、多页、自动流水号、GS1/EAN、checkDigit | [范围与交付物](#01--范围与交付物) |
| 接入验收 | Schema、表达式向量、字体锁定、实际 DPI 与实机扫码 | [开发接入与验收](#14--开发接入与验收) |

下面按模板结构 → 元素属性 → 表达式规则与函数 → 校验与验收展开说明。

## 01 / 范围与交付物

核心能力：文本、直线、矩形、QR Code、Code 128、图片；单位统一为毫米；支持固定布局与白名单表达式。所有核心元素和本文函数必须实现，才能声明支持 `Label Template 1.0`。字体、目标 DPI、纸张和驱动需要部署方配置并验收。

本版不支持表格、循环、富文本、脚本、远程资源、多页模板和模板内自动流水号。每次解析由调用方传入一个数据对象；流水号由调用方生成并传入。后续增加能力必须通过版本或明确协商，不能静默忽略。

交付：`SPEC.md`（本文件）、`template.schema.json`（结构校验）、`examples/label.json`（模板）、`examples/image-label.json`（内嵌图片模板）、`examples/conformance.json`（一致性向量）、`index.html`（离线可浏览网页）。Schema 无法替代本文的表达式、编码与布局语义校验。

## 02 / 最小模板

```json
{
  "version": "1.0",
  "name": "通用信息标签",
  "unit": "mm",
  "canvas": { "width": 60, "height": 40 },
  "elements": [
    { "id": "title", "type": "text", "x": 3, "y": 3,
      "width": 54, "height": 5, "content": "编码：${ItemCode}",
      "fontFamily": "Microsoft YaHei", "fontSize": 3 },
    { "id": "sn", "type": "text", "x": 3, "y": 10,
      "width": 32, "height": 5, "content": "${SN}",
      "fontFamily": "Arial", "fontSize": 2.5 },
    { "id": "qr", "type": "qrcode", "x": 39, "y": 18,
      "size": 18, "content": "${SN}", "errorCorrection": "M",
      "quietZoneModules": 4 }
  ]
}
```

业务数据独立传递，例如 `{"ItemCode":"ITEM-20261216","SN":"SN202612160001"}`。模板不存业务数据、打印机名称或打印份数。JSON 使用 UTF-8，无 BOM，严格禁止注释、尾逗号、重复键、NaN 和 Infinity；拒绝孤立的 Unicode 代理码元及非法 UTF-8。对象键顺序不影响结果，元素数组顺序决定覆盖关系。

## 03 / 顶层字段

| 字段 | 类型 / 默认 | 约束 |
| --- | --- | --- |
| version | string，必填 | 当前仅 `1.0`；不认识的版本必须拒绝 |
| name | string，必填 | 1–128 个 Unicode 标量值，显示名称，不作为唯一标识 |
| unit | string，必填 | 固定 `mm`，包括字体大小、线宽与所有几何长度 |
| canvas | object，必填 | width、height 均为 >0 且 ≤1000 的有限数值 |
| elements | array，必填 | 1–1000 个元素；依次绘制，后者覆盖前者 |
| extensions | object，可选 | 仅元数据，键应使用组织域名；不得改变打印结果 |

除 `extensions` 内部外，未知字段必须报错，避免拼写错误被忽略。所有字段名、变量和函数名区分大小写。数值最多保留 4 位小数，负零视为零。几何数值范围见 Schema；元素位置、旋转或描边导致超出画布时不得阻止打印，超出部分按画布边缘裁剪，其余部分继续输出。元素完全在画布外时不输出该元素，但继续处理后续元素。缺省值由规范定义，设计器应在导出时写出重要值。

## 04 / 坐标、字体与渲染

原点在标签左上角，X 向右，Y 向下。`x/y` 是元素未旋转外框的左上角；直线以 `startX/startY` 为锚点。`rotation` 只允许 0、90、180、270，默认 0，绕锚点顺时针旋转，旋转后不重新定位。比如在 (10,10) 的 6×2 框旋转 90°，外框为 X=8..10、Y=10..16。

默认纸面白色，所有内容黑色，线条与矩形无填充，元素不绘制白色底板。透明文本框不会清除先前内容，条码静区必须保持干净；元素边界即使相交也须检查条码及其静区没有被其他元素侵入。

毫米到设备点：`dots = floor(mm × dpi / 25.4 + 0.5)`。先在毫米空间计算变换、外框，再量化绝对坐标；矩形两端分别量化，不能通过反复累加舍入后的宽度定位。线宽量化至少 1 点。布局不能因 DPI 改变尺寸或自动缩放整页，驱动必须关闭“适应纸张”。实际 DPI 由渲染端提供，不写入模板。

`fontSize` 是字体 em 高度（mm），不是字形实际墨迹高度。换算为 pt：`fontSize × 72 / 25.4`，3mm≈8.504pt。文本以框顶部对齐，基线为框顶部加字体 ascent；使用字体 OS/2 表的 sTypoAscender/sTypoDescender，缺少时使用 hhea 表的 ascent/descent，按 unitsPerEm 换算，不使用操作系统控件的内边距。单行同样按此基线定位；多行基线间距为 `fontSize × lineHeight`。禁止字距调整和连字，按字体 cmap 映射字形并累加 hmtx advance；可见墨迹是否超框按实际字形外接框判定。

正式使用时必须由部署方约定字体文件及 SHA-256，`fontFamily` 映射到这一份文件；bold=true 必须有对应粗体文件，禁止合成粗体。缺字、缺字体、字体摘要不匹配必须阻止打印，禁止静默替换。字体文件不嵌入本版 JSON，字体授权与分发由部署方负责。相同 JSON 本身不能保证不同字体版本下像素一致。

## 05 / 元素通用字段

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| id | string，可选 | 1–64 字符，首字符允许中文、英文字母或下划线，后续允许中文、英文字母、数字、下划线和短横线；同模板唯一，区分大小写，建议必写。中文范围为 U+3400–U+4DBF、U+4E00–U+9FFF，如 `产品名称`、`二维码_SN01`。不允许空格、换行及其他标点；不自动执行 Unicode 归一化。元素 ID 不是表达式变量名，不改变表达式变量规则 |
| type | string，必填 | text / line / rect / qrcode / barcode / image |
| visible | boolean 或表达式，默认 true | 表达式必须是完整 `${...}` 并返回 boolean，字符串 `"false"` 不算布尔值 |
| rotation | integer，默认 0 | 0 / 90 / 180 / 270 |

visible=false 时跳过该元素的内容求值和运行时几何检查；模板结构仍须合法。不得把任意字符串或数字自动转为布尔值。所有几何、字体、编码选项必须是静态字面值；只有 `content` 与 `visible` 支持表达式。

## 06 / 文本 text

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| x、y | number，必填 | −1000 至 1000，毫米；允许位于画布外 |
| width、height | number，可选 | >0；缺省分别为 max(0,canvas.width−x)、max(0,canvas.height−y)（旋转前计算）；推导为 0 时不输出该文本，继续打印 |
| content | string，必填 | 允许文字与多个表达式混排；求值结果允许为空 |
| fontFamily | string，必填 | 1–128 字符；部署字体映射名 |
| fontSize | number，必填 | >0 且 ≤100mm |
| bold | boolean，默认 false | 使用对应字重文件 |
| align | string，默认 left | left / center / right，按 advance 对齐 |
| wrap | boolean，默认 false | false 时将换行符替换为空格；true 时允许换行 |
| lineHeight | number，默认 1.2 | 1–3，em 倍率 |
| overflow | string，默认 clip | 固定为 clip；文本超框直接裁剪，不报错、不阻止打印 |

所有文本先将 CRLF、CR 规范为 LF，wrap=false 时将每个 LF 替换为一个普通空格。wrap=true 时，保留空行、空格和制表符以外的全部字符。制表符一律拒绝。按 Unicode 标量值逐个贪心排入当前行，超出宽度前换行，不进行单词回退、连字或自动断词。一个字符本身超过框宽时独占一行，超出部分裁剪；继续排后续字符。多行文本第一行在顶部，逐行按 align 对齐；超出框高按 overflow 处理。

文字溢出不拦截打印。overflow 默认为且仅支持 clip：按旋转后的文本框硬裁剪，再按标签画布裁剪，不缩小字号、不自动加省略号。被裁掉的内容不再输出，其余元素照常打印；不得因此要求用户确认或停止输出。业务按字符截断使用 ellipsis，不能代替实际排版测量。v1 核心保证中文与基本拉丁文字；需要复杂文字塑形的输入必须拒绝并报告 UNSUPPORTED_TEXT，由后续能力扩展约定。

## 07 / 直线与矩形

### 直线 line

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| startX、startY | number，必填 | −1000 至 1000mm，起点，同时作为旋转锚点 |
| endX、endY | number，必填 | −1000 至 1000mm，终点；不得与起点完全相同 |
| lineWidth | number，默认 0.2 | >0 且 ≤10mm，描边宽度 |
| lineStyle | string，默认 solid | 固定为 solid，实线 |

支持横线、竖线和斜线。两端使用平头（butt），描边以路径为中心。rotation 绕 startX/startY 顺时针旋转，不重新定位。描边或旋转后越出画布的部分裁掉，其余内容继续打印；完全在画布外时不输出该元素，继续处理后续元素。

### 矩形 rect

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| x、y | number，必填 | −1000 至 1000mm，未旋转外框左上角 |
| width、height | number，必填 | >0 且 ≤1000mm，矩形外框宽高 |
| lineWidth | number，默认 0.2 | >0 且 ≤10mm，同时不得大于 width、height 中的较小值 |
| lineStyle | string，默认 solid | 固定为 solid，实线 |

矩形路径沿外框内缩半个线宽，保证实际描边外缘恰好等于指定外框，直角连接（miter）。矩形无圆角、无填充，不擦除先前绘制的内容。rotation 绕 x/y 旋转；越出画布时裁剪并继续打印。

## 08 / 二维码 qrcode

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| x、y | number，必填 | −1000 至 1000mm，未旋转正方形外框左上角 |
| size | number，必填 | >0 且 ≤1000mm，包括静区的正方形外框边长 |
| content | string，必填 | 支持固定内容与表达式；求值后不得为空，不自动 trim 或添加字符 |
| errorCorrection | string，默认 M | L / M / Q / H，二维码纠错等级 |
| quietZoneModules | integer，默认 4 | 4–16，四周静区宽度，单位为模块 |

不得为适配外框而裁剪二维码矩阵或拉伸模块；但元素越出画布时，仍按统一规则裁掉画布外部分并继续打印，裁剪后的二维码可能无法识别。

编码固定 QR Code Model 2，自动选择最小可容纳版本（1–40），单一 Byte 段，UTF-8，无 BOM；含非 ASCII 字符时必须写 ECI 26，纯 ASCII 时不写 ECI。禁止库自行改成数字或字母数字分段。掩码按 QR 规范最低罚分选择，同分取编号最小者。不得重复转义、拼接 URL 或添加换行。

设二维码有效矩阵为 N 个模块，静区 q 个模块，目标 DPI 下外框可用点数为 D，单模块点数 `m=floor(D/(N+2q))`。m<2 必须报 CODE_TOO_SMALL，实际使用时应至少 3 点并实机扫码。完整符号居中在外框，余量左/上取 floor(余量/2)，右/下取剩余量；用整点方块绘制，禁止插值。旋转前先形成该正方形栅格。

## 09 / 条码 barcode

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| x、y | number，必填 | −1000 至 1000mm，未旋转外框左上角 |
| width、height | number，必填 | >0 且 ≤1000mm，包括静区，不含人眼可读文本 |
| content | string，必填 | 支持固定内容与表达式；求值后为 1–256 个 U+0020–U+007E 字符 |
| format | string，必填 | 当前固定为 code128 |
| quietZoneModules | integer，默认 10 | 10–30，左右静区宽度，单位为模块 |

需要显示条码字符时另放 text 元素。v1 Code 128 固定使用子集 B：起始符 Start B=104，不切换子集，不支持 GS1/FNC。校验值为 `(104 + Σ(codeValue[i] × (i+1))) mod 103`，codeValue=ASCII−32；校验符由引擎生成，不得追加到业务内容。

n 个字符的总模块数（含静区）为 `11×(n+2)+13+2q`。模块点数取 width 对应点数除总模块数后向下取整；小于 2 报 CODE_TOO_SMALL，条码水平居中，左右余量按二维码规则处理。条高占整个 height。越出画布时按画布边缘裁剪并继续打印，裁剪后的条码可能无法识别。不能为了装入宽度做非整数缩放。引擎应检查所有条码静区与其他可见元素几何外框不相交。

## 10 / 图片 image

| 字段 | 类型 / 默认 | 说明 |
| --- | --- | --- |
| x、y | number，必填 | −1000 至 1000mm，未旋转图片外框左上角 |
| width、height | number，必填 | >0 且 ≤1000mm，目标外框；图片自身 DPI 元数据不影响物理尺寸 |
| src | string，必填 | 完整 Data URI：`data:image/png;base64,...` 或 `data:image/jpeg;base64,...` |
| fit | string，默认 contain | contain / cover / stretch，见下表 |
| threshold | integer，默认 128 | 0–255，单色打印的黑白阈值；亮度低于此值输出黑点 |

图片作为平铺元素放入 elements，可用于标志、图标或固定插图。支持内嵌 PNG 和 JPEG，不依赖外部文件；图片与其他元素一样按数组顺序绘制，并支持 id、visible、rotation。src 不支持变量或表达式。

### 图片来源与解码

src 必须内嵌完整图片字节，使用标准 Base64 字母表与正确的等号补位，禁止空白和 URL-safe Base64。MIME 类型必须与解码后的真实格式一致。拒绝 HTTP/HTTPS、文件路径、file URI、SVG、GIF、WebP 等来源或格式。PNG 支持 8 位灰度、灰度加透明、RGB、RGBA；JPEG 支持 8 位灰度或 RGB。其他位深、色彩类型、动画、多页或损坏图片报 INVALID_IMAGE。导出端应先转换为上述格式。

单张图片解码前的原始文件字节不超过 256KiB，原始像素宽高各为 1–4096，像素总数不超过 1600 万；必须先检查尺寸再分配完整像素缓冲区。整个模板仍遵守 1MiB 上限（包含 Base64 字符串）。src 不受普通业务字符串的 4096 字符限制。超出资源限制报 RESOURCE_LIMIT，不能静默跳过损坏或不支持的图片。

忽略 EXIF 旋转、图片 DPI 和 ICC/Gamma 元数据；像素按 sRGB 通道值处理。导出端必须预先将方向修正到像素数据中。使用 rotation 做模板内的旋转，锚点与其他矩形元素相同。

### 缩放方式

| fit | 行为 | 留白与裁剪 |
| --- | --- | --- |
| contain | 等比例缩放，完整放入目标外框 | 水平、垂直居中；剩余区域透明，不输出黑点 |
| cover | 等比例缩放，铺满目标外框 | 水平、垂直居中，超出目标外框的图片像素裁掉 |
| stretch | 分别缩放宽高，完全匹配目标外框 | 无留白，可能改变原始比例 |

先按实际 DPI 量化目标外框的绝对两端坐标，得到整数点宽高 W、H。若任一为 0，该元素不输出，继续打印。源图宽高为 sw、sh：contain 的缩放率为 min(W/sw,H/sh)，cover 为 max(W/sw,H/sh)；绘制尺寸保持此浮点比例并居中，禁止提前舍入缩放率。stretch 的两个方向分别取 W/sw 和 H/sh。

使用最近邻采样：对每个目标点的中心，反算源坐标并取 floor；落在源图外的点透明。禁止平滑、锐化或抖动，以避免不同实现默认滤镜影响结果。最后应用元素旋转，并按标签画布裁剪；部分或完全越界均不阻止后续打印。

### 透明度与黑白输出

每个源像素先与白色计算通道值：`C = floor((alpha × sourceC + (255−alpha) × 255 + 127) / 255)`，alpha 为 0–255，无透明度时取 255。再计算整数亮度 `Y = floor((299R + 587G + 114B + 500) / 1000)`；Y < threshold 时输出黑点，否则不输出。白色和透明区域不擦除已绘制的内容，图片外框不铺白底。threshold=0 时整张图不输出黑点；所有预览与打印端均使用同一规则。

### 使用示例

下例说明字段结构，省略号是占位说明，不能直接用于打印。完整有效的内嵌 PNG 见 examples/image-label.json，可直接交给解析器。

```json
{
  "id": "logo",
  "type": "image",
  "x": 50,
  "y": 3,
  "width": 7,
  "height": 7,
  "src": "data:image/png;base64,...",
  "fit": "contain",
  "threshold": 128,
  "rotation": 0
}
```

## 11 / 表达式语法与求值

表达式只允许出现在 content、visible 中。示例：`"批次：${if(isBlank(BatchNo),\"N/A\",BatchNo)}"` 是 JSON 字符串。JSON 解码后再解析表达式；不得使用 eval、动态脚本或宿主语言表达式编译器。

语法：变量为 `[A-Za-z_][A-Za-z0-9_]*`，允许点连接对象路径，如 `Order.CustomerName`；禁止数组访问、动态属性、原型属性 `__proto__` / `prototype` / `constructor`。仅访问输入对象自己的键。字面量为 JSON 数字、双引号 JSON 字符串、true、false、null；支持括号、函数嵌套、比较运算符 `== != > >= < <=`，比较优先级低于函数调用；比较不可链式书写。不支持加减乘除、赋值、逻辑运算符或字符串单引号。

```text
expr    := primary [compare primary]
primary := literal | path | name '(' [expr {',' expr}] ')' | '(' expr ')'
compare := '==' | '!=' | '>' | '>=' | '<' | '<='
```

词法层忽略字符串外的 ASCII 空格、制表符和换行；保留字 true/false/null 不可作为变量名。路径中间节点缺失或为 null 时返回 null，非对象标量或数组被继续取属性时报 TYPE_ERROR。变量缺失得到 null，不立刻报错；但用在最终 content 的未处理 null 必须报 MISSING_VALUE。`isBlank` 和 if 可用于兜底。数据类型只允许 JSON 值；数组、对象不能转文本。表达式整体用于 content 时也输出字符串：布尔值为小写 true/false，数值用十进制最短无指数表示，负零为 0；null 必须显式处理。普通模板片段中的换行遵守 text.wrap，条码内容不得自动 trim。

字面量 `${` 用 `$${` 表示；扫描时先消费 `$${` 为普通字符，不再递归解释。表达式返回值不再次当模板解析，能避免数据中的 `${...}` 被执行。解析结束符必须识别字符串和括号，不能用一个正则粗暴截断；例如 `${concat("}",SN)}` 合法。

eq/ne 和 ==/!= 使用严格同类型比较；null 仅等于 null，数字按十进制值比较；对象与数组比较报类型错误。gt/gte/lt/lte 和关系运算符只接受两个数字，不做隐式转换。if 仅计算被选择的分支，其他函数从左到右求值。所有函数参数数量固定，concat/sum 至少一个。

字符串操作按 Unicode 标量值计数，禁止按 UTF-16 码元截断；不自动执行 Unicode 归一化。空白定义固定为 U+0009–000D、0020、0085、00A0、1680、2000–200A、2028、2029、202F、205F、3000。计数参数必须是整数并满足下面的范围。除明确说明外，null、错误类型、参数越界均报错。

## 12 / 函数表

| 函数 | 精确定义 | 调用示例（表达式主体） |
| --- | --- | --- |
| substr(s,start,len) | s 为字符串；start、len≥0，0 起始；超出尾部截到末尾，start 超长返回空串 | `substr("ABCDE",1,2)` → BC |
| left(s,n)、right(s,n) | n≥0，最多取 n 个字符；n=0 返回空串 | `left("ABCDE",2)` → AB；`right("ABCDE",2)` → DE |
| mid(s,pos,len) | pos≥1，len≥0；等价 substr(s,pos−1,len) | `mid("ABCDE",2,2)` → BC |
| concat(a,...) | 参数为非 null 标量，按 content 转文本规则拼接 | `concat("P-","001")` → P-001 |
| trim(s) | 删除两端上述空白 | `trim(" A ")` → A |
| replace(s,old,new) | 区分大小写，全部不重叠替换；old 不得为空；new 不再参与匹配 | `replace("A-B-C","-","")` → ABC |
| upper(s)、lower(s) | 仅转换 ASCII A–Z/a–z；其他字符原样保留，避免语言环境差异 | `upper("ab")` → AB；`lower("AB")` → ab |
| ellipsis(s,maxLen) | maxLen≥0；超长时 maxLen≤3 返回相应个数的点，否则取前 maxLen−3 个字符加 `...`；总长≤maxLen | `ellipsis("ABCDEFG",5)` → AB... |
| if(cond,a,b) | cond 必须为 boolean，惰性选择分支 | `if(true,"OK","NG")` → OK |
| isBlank(s) | null、空串、全为空白的字符串为 true；其他标量 false；数组/对象报错 | `isBlank(null)` → true |
| not(b) | 仅 boolean 取反 | `not(false)` → true |
| eq(a,b)、ne(a,b) | 严格比较，规则同 ==、!= | `eq(1,1)` → true；`ne(1,2)` → true |
| gt(a,b)、gte(a,b)、lt(a,b)、lte(a,b) | 仅数字比较 | `gt(2,1)`、`gte(2,2)`、`lt(1,2)`、`lte(2,2)` → true |
| num(v) | 数字原样返回；字符串须为严格 JSON 数字语法，无空白/千分位；非法数字字符串及其他类型报 TYPE_ERROR | `num("12.5")` → 12.5 |
| round(v,dec) | v 为数字，dec 为 0–10 整数，十进制中点远离零，如 −1.235→−1.24 | `round(-1.235,2)` → -1.24 |
| floor(v)、ceil(v) | 数字向负无穷/正无穷取整 | `floor(-1.2)` → -2；`ceil(-1.2)` → -1 |
| sum(v,...) | 全部为数字，十进制求和；不展开数组 | `sum(0.1,0.2)` → 0.3 |
| formatNumber(v,pattern) | v 为数字；pattern 仅 `0`、`0.0…`、`#.0…`、`#,##0`、`#,##0.0…`，1–10 位小数；固定 ASCII 逗号与点，先按 round 舍入，始终输出整数位和固定小数位 | `formatNumber(1234.5,"#,##0.00")` → 1,234.50 |
| formatDate(dt,fmt) | 按输入日期自带的时区偏移输出时间；支持 yyyy MM dd HH mm ss，以从左到右最长 token 匹配，其他字符原样；不支持语言名称、星期与本地化格式 | `formatDate("2026-12-16T09:00:00+08:00","yyyyMMdd")` → 20261216（输入偏移 +08:00） |
| dateAdd(dt,n,unit) | n 为整数；unit 仅 second/minute/hour/day，day 固定 24h，按绝对时间偏移；返回 UTC ISO 字符串，固定毫秒和 Z | `dateAdd("2026-12-16T00:00:00Z",7,"day")` → 2026-12-23T00:00:00.000Z |
| now() | 返回本次解析开始时捕获的当前时间（带时区的 ISO 字符串）；同次解析固定，禁止每元素读系统时钟 | `formatDate(now(),"yyyyMMdd")` → 按本次解析的固定时间输出日期 |
| barPad(s,len,padChar) | s 为字符串；len≥0，padChar 恰好一个 Unicode 标量值，向左补齐；原串过长原样返回 | `barPad("123",6,"0")` → 000123 |

所有日期输入须为带 Z 或 ±HH:mm 偏移的 `yyyy-MM-ddTHH:mm:ss[.SSS]Z` 形式字符串（小数秒可 1–3 位）。拒绝无时区、非法日期、闰秒与日期溢出；支持年份 0001–9999。时区仅支持 `Z` 或固定偏移 ±HH:mm（范围 −14:00 至 +14:00），formatDate 保留输入偏移，不转换为宿主本地时区；比较日期需由业务预先转换，不支持字符串日期大小比较。

数值运算使用十进制，最大 28 位有效数字、最多 10 位小数，中间值超界必须 NUMERIC_RANGE，不得静默溢出或使用二进制浮点近似决定中点。输入数字也受此限制；SN、标识编码必须以字符串传递以保留前导零。本版不提供泛化 checkDigit 函数；Code 128 校验由编码器内部完成，EAN 等未来按码制单独约定。

## 13 / 校验、安全与错误

推荐流水线：严格解码 JSON → 校验版本/Schema → 解析所有表达式 → 校验输入数据限制 → 求值 visible/content → 字体、条码编码与图片解码 → 毫米布局 → 设备点量化与静区检查 → 按文本框与画布裁剪 → 输出标签。不可见元素也要完成表达式语法解析，但不执行其内容。

资源硬限制：模板 UTF-8 ≤1MiB，单个 content ≤4096 个 Unicode 标量值，求值后的 content ≤4096；每次传入的数据对象 UTF-8 ≤64KiB、嵌套深度≤16；字符串输入≤4096，单表达式≤1024 字符、语法嵌套≤16、函数调用≤128 次。渲染单页最多 1000 万像素，超出报 RESOURCE_LIMIT。限制是协议上限，主机可事先声明更低能力并拒绝解析，图片资源限制另见图片章节。不得因资源超限静默截断输入数据；按本文规则进行的文本框或画布裁剪不属于资源超限处理。

打印后端必须将内容作为数据传递给绘图库或正确转义的打印指令参数，禁止将变量原样拼接进 ZPL/TSPL/SQL/命令行。禁止任意文件、网络、脚本与环境变量访问。原始输入数据可能含敏感信息，错误日志默认只记录字段路径和索引，不输出完整 SN。

| code | 触发条件 |
| --- | --- |
| INVALID_JSON / INVALID_TEMPLATE / UNSUPPORTED_VERSION | 解码、字段、版本错误 |
| RESOURCE_LIMIT | 模板、数据或渲染资源限制不满足 |
| EXPRESSION_SYNTAX / UNKNOWN_FUNCTION | 表达式非法或函数未实现 |
| MISSING_VALUE / TYPE_ERROR / NUMERIC_RANGE / INVALID_DATE | 缺值、类型、数值或日期错误 |
| FONT_UNAVAILABLE / UNSUPPORTED_TEXT | 字体未配置、字重/字形缺失或不支持的文字 |
| INVALID_IMAGE | 图片来源、Base64、格式或像素数据不合法 |
| INVALID_CODE / CODE_TOO_SMALL / QUIET_ZONE_COLLISION | 条码内容非法、模块太小或静区被侵入 |

文字溢出和元素越界不作为错误返回；实现可记录非阻断提示，但必须继续输出。此规则不改变 JSON 格式、表达式或字体等其他错误的处理方式。

错误结果至少包含 code、message、elementId（存在时）与 JSON Pointer path。例如 `{"code":"MISSING_VALUE","elementId":"sn","path":"/elements/1/content","message":"SN 未提供"}`。语法错误应再返回 expressionOffset（JSON 解码后的 content 内，Unicode 标量值偏移，从 0 开始）。本版不规定 HTTP 状态码与传输协议。

## 14 / 开发接入与验收

1. 先加载 Schema 做结构校验，补全默认值，但不要修改源文件。
2. 独立实现表达式解析器、毫米布局器和打印适配器，使用白名单函数。
3. 对照 examples/conformance.json 运行表达式与几何向量；这些只是起始测试，不能替代完整协议测试。
4. 安装并锁定字体文件与摘要，以实际 DPI 生成预览，保存样张与扫码结果。
5. 验收缺值兜底、超长中文、emoji 截取、负数舍入、跨时区、旋转与静区冲突；确认文字溢出、部分越界和完全越界均继续打印，不作为失败。
6. 验收 PNG/JPEG 解码、透明度、三种 fit、黑白阈值、图片旋转与越界裁剪。
7. 在 203/300/600dpi、实际耗材和打印浓度下检查最小模块、字迹与裁切。预览通过不等于实物可扫。

本交付是可供实现和评审的协议草案与静态说明站点，不包含实际打印引擎、驱动或多语言 SDK。浏览器标签示意图用于说明布局，不作为字体测量与扫码验收基准。
