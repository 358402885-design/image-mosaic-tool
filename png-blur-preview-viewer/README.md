# PNG 模糊预览查看器（Windows）

## 功能
- 选择一个文件夹，扫描其中的 PNG 图片。
- 批量生成模糊预览，保存在所选文件夹下的 `_模糊预览` 子文件夹。
- 在软件左侧点击模糊预览，右侧显示对应的清晰原图。
- 不覆盖、不压缩、不修改原始 PNG。

## 构建 Windows EXE
GitHub Actions 会在 Windows runner 上构建单文件 EXE。构建完成后，在仓库的 Actions → 对应运行记录 → Artifacts 下载 `PNG模糊预览查看器-Windows-EXE`。

## 使用
启动 EXE → 选择 PNG 文件夹 → 点击左侧模糊预览查看清晰原图。
