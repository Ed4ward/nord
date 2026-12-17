# NORD 色彩实测与复算

[跨品牌评测 · 45 对照片](bench/README.md) · [新增 25 对逐张报告](https://ed4ward.github.io/nord/research/bench/results/multi.html)

[16 位空间色彩与导出实测](bench/README.md) · [逐图报告](https://ed4ward.github.io/nord/research/bench/results/precision.html)

[打开 NORD](https://ed4ward.github.io/nord/) 后选「实拍标定」。普通室外照片先试「相机 / 手机 → 自适应 · 日光」，人像和近景可选「保留明度」，再拖动强度比较。只有在输入是矩阵转换后、按 sRGB 编码、尚未加入成像曲线的图像时，才建议选「平直 sRGB」。部分 X1D 系列 3FR、FFF 可按上面的 16 位路径导入。

## 测量结果

以下数值是不同输入和相应目标之间的平均 CIEDE2000 色差，越低越接近。旧版为自然色彩 85%，实测为各方案 100%，其它调整归零。「等明度」将预测值的 CIE Lab 明度替换为目标明度，帮助判断颜色本身的变化。每行的目标、样本和划分方式不同，不能跨行给方案排优劣。

| 输入与目标 | 验证方式 | 输入 | 旧版 | 实测 | 等明度，输入 → 实测 |
| --- | --- | ---: | ---: | ---: | ---: |
| 日光 JPEG → X2D II 公开成片 | 6 组轮流留出 | 8.33 | 9.74 | 6.83 | 3.99 → 3.78 |
| X2D 矩阵显影 → 3FR 内嵌 JPEG | 首张四个象限轮流留出 | 5.80 | 5.66 | 1.96 | 2.52 → 1.53 |
| 同一庭院第二次曝光 → 机内预览 | 仅用第一张拟合 | 5.78 | 5.64 | 1.82 | 2.51 → 1.40 |
| X 系列 16 位预览经矩阵转换 → FFF 的 8 位预览 | 10 组轮流留出 | 13.91 | 12.71 | 7.69 | 4.33 → 3.16 |

**最影响使用的发现是输入所处的处理阶段。** 在同样的 6 组日光成片上，直接加机内曲线或 FFF 曲线，平均色差分别升到 13.51 和 21.94。以输入灰阶 128 为例，三个方案在绿色通道的输出分别约为 117、157、198。相机预览和软件预览也有明显差异。

[哈苏对 HNCS 的说明](https://www.hasselblad.com/learn/hasselblad-natural-colour-solution/)涉及传感器校准、白平衡、查找表和胶片曲线。NORD 从可观测的输入输出独立估计映射。照片没有记录完整的场景光谱、局部处理和传感器校准数据。这些结果不能证明还原了专有算法，也不能等同于 Phocus 全分辨率导出。网页和 .cube 使用相同的 33³ sRGB 三线性插值。空间去雾仅对照片生效。

## 普通照片的跨设备检验

[无机内预览的自动重拟合和新评测](bench/README.md) · [逐图报告](https://ed4ward.github.io/nord/research/bench/results/daylight.html)。以下记录是原固定日光方案。

源图来自 gregt 的 [富士与哈苏对拍](https://www.mobile01.com/topicdetail.php?f=547&t=7239081)和[相册](https://www.flickr.com/photos/greg_tsai/albums/72177720332713949)，以及 James Artaius 的 [OPPO 与哈苏对拍](https://www.digitalcameraworld.com/cameras/mirrorless-cameras/can-a-200mp-phone-outshoot-a-100mp-camera)。两个来源的白平衡、曝光、显影处理和场景都不同。富士 14–16 和 17–18 各为一组，手机 21–24 各为一组。使用手选区域与 SIFT 匹配、RANSAC 筛选后的邻域中值。共 9 对、883 个对应区域，见同目录 day.csv。先在照片内平均，再在组内和各组间等权平均。

在 OKLab 中拟合明度、色度差值。模型使用明度中段权重、其与中心化明度的乘积、两个色度分量、色度幅度和中段权重的平方。用带正则化的迭代加权最小二乘减小异常点影响，输出在高饱和区域限制外推。6 组中 5 组好于输入，富士 14–16 组由 8.25 升至 8.71。

进一步把同一设备的全部图像留出，得到以下结果。

| 训练 → 测试 | 输入 | 预测 | 等明度，输入 → 预测 |
| --- | ---: | ---: | ---: |
| 仅手机 → 富士 | 9.10 | 7.95 | 3.97 → 4.41 |
| 仅富士 → 手机 | 7.94 | 6.89 | 4.00 → 3.95 |

总色差的改善主要来自明暗。只看颜色时，跨设备迁移到富士反而变差。数据筛选和模型选型参考了这批样本的表现，验证属于探索性分析。缺少独立摄影师、不同肤色、混合照明及夜景的盲测。

## 相机与 FFF 预览

- X2D 100C 两张 3FR 均来自 [raw.pixls.us](https://raw.pixls.us/)。按标签裁切、扣黑电平、归一化并应用白平衡。每隔 84 像素汇总一个 60 × 60 Bayer 区域，与相应的 20 × 20 JPEG 区域配对。首张 14,214 个样本拟合单调 33 节点曲线，再拟合随明度变化的 OKLab 残差。首张的空间验证按区域总数加权，第二张仅复测。两张的色彩范围接近，亮部和高饱和区域主要靠平滑约束。
- FFF 包括 [官方 X 系列样片](https://www.hasselblad.com/learn/sample-images/x-system/) 9 份和同一庭院的 2 份 X2D 文件。旋转对齐 16 位和 8 位图层，按 9 像素间距取 7 × 7 均值。X2D 两份合并，共 10 组 136,404 个区域，9 组改善。对每组估计带二阶平滑惩罚的单调曲线，取训练组各节点中位数，再估计明度相关的色度残差。
- 两条路径均使用文件中的颜色矩阵与 D65 sRGB 矩阵组合，按行归一化后求逆。X2D FFF 借用对应 3FR 的矩阵。该转换近似处理了白点，未完整实现 DNG 色适应。排除矩阵转换后超出 sRGB 的样本，未标色彩空间的预览按 sRGB 解释。镜头校正、预览缩放和压缩可能造成剩余偏差。

## 复算

在本仓库的 research 目录运行。需要 Python 3、Node.js 和以下 Python 依赖。table.cjs 读取本仓库 index.html 的调色函数，逐折替换系数。脚本会比较重新拟合的完整 LUT 和发布版 LUT。

```sh
python3 -m pip install numpy scipy scikit-image tifffile opencv-python-headless
python3 reproduce.py
```

上面的命令可直接复算日光数据。完整复算时按下表在同目录放置原始文件，再运行 `python3 reproduce.py --raw`。脚本仅适配下述样本的图层和传感器布局。仓库不附原始照片。

| 本地文件名 | 来源 |
| --- | --- |
| official0.fff | [x1d-II-sample-02.fff](https://cdn.hasselblad.com/samples/x1d-II-50c/x1d-II-sample-02.fff) |
| official1.fff | [x1d-ii-xcd45p-01.fff](https://cdn.hasselblad.com/samples/xcd-lenses/x1d-ii-xcd45p-01.fff) |
| official2.fff | [x1d-ii-xcd45p-02.fff](https://cdn.hasselblad.com/samples/xcd-lenses/x1d-ii-xcd45p-02.fff) |
| official3.fff | [x1d-II-sample-01.fff](https://cdn.hasselblad.com/samples/x1d-II-50c/x1d-II-sample-01.fff) |
| official4.fff | [XCD-120-01.fff](https://cdn.hasselblad.com/samples/xcd-lenses/XCD-120-01.fff) |
| official5.fff | [XCD-120-02.fff](https://cdn.hasselblad.com/samples/xcd-lenses/XCD-120-02.fff) |
| official6.fff | [XCD-120-03.fff](https://cdn.hasselblad.com/samples/xcd-lenses/XCD-120-03.fff) |
| official7.fff | [XCD-120-04.fff](https://cdn.hasselblad.com/samples/xcd-lenses/XCD-120-04.fff) |
| official8.fff | [02709.fff](https://cdn.hasselblad.com/f/77891/x/f3c22318d0/02709.fff) |
| 6565.3FR | [raw.pixls.us 6565](https://raw.pixls.us/getfile.php/6565/nice/Hasselblad%20-%20X2D%20100C%20-%2016bit%20%284:3%29.3FR) |
| 6566.fff | [raw.pixls.us 6566](https://raw.pixls.us/getfile.php/6566/nice/Hasselblad%20-%20X2D%20100C%20-%2016bit%20%284:3%29.fff) |
| 6567.3FR | [raw.pixls.us 6567](https://raw.pixls.us/getfile.php/6567/nice/Hasselblad%20-%20X2D%20100C%20-%2016bit%20%284:3%29.3FR) |
| 6568.fff | [raw.pixls.us 6568](https://raw.pixls.us/getfile.php/6568/nice/Hasselblad%20-%20X2D%20100C%20-%2016bit%20%284:3%29.fff) |

## 色相校正与持续评测

平直 sRGB 现默认使用「X 系列 · 色相校正」。原版 FFF 和机内预览仍可选择。上述历史标定结果保留用于对照。新版以独立发布的官网 JPEG 为测量目标，见[离线评测及逐项结果](bench/README.md)。在仓库根目录执行 `python3 research/bench/run.py` 即可复测。
