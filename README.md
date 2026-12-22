# 通用标签模板规范站点

通用标签模板格式、表达式与渲染约束的静态说明站点。

- 双击 index.html 即可离线浏览；也可执行 `python -m http.server 8080 --bind 127.0.0.1`，打开 http://127.0.0.1:8080。
- 对外发布时，将 index.html、assets、SPEC.md、template.schema.json、examples 原样放到任意静态站点目录。当前未部署公网地址。
- 修改 SPEC.md 后执行 `python build.py` 重新生成网页。样例与 Schema 的源定义也在 build.py。
- 执行 `python verify.py` 检查构建一致性、链接、示例与 Schema 结构。

SPEC.md 是规范正文；template.schema.json 仅校验模板结构，表达式及跨字段语义仍以正文为准。本仓库不包含打印引擎。

图片元素使用内嵌 PNG/JPEG；完整示例见 examples/image-label.json。图片源数据由 build.py 生成，示例不依赖外部文件。
