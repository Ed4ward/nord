# NORD 第三方素材与来源

NORD 的原创代码采用 [MIT 许可证](LICENSE)。以下摄影作品保留各自的授权条款。

## 内置示例照片

`index.html` 内嵌了三张示例照片，均适用 [Unsplash License](https://unsplash.com/license)。复制或分发含有这些照片的 HTML 文件时，请同时遵守该许可。

| 应用内文件名 | 摄影师 | 原作 |
| --- | --- | --- |
| Dolomites.jpg | Alan Jiang | [山谷村庄与群峰](https://unsplash.com/photos/a-small-village-nestled-in-a-valley-below-jagged-mountains-XBaklIFBd8U) |
| Portrait.jpg | Daniel Gamez | [日光人像](https://unsplash.com/photos/woman-in-gray-and-white-shirt-nVrPtMsssXk) |
| Lofoten.jpg | Alex He | [雪山、海湾与红屋](https://unsplash.com/photos/snowy-mountains-overlook-a-frozen-bay-with-a-red-house-GTLHHWZGMAs) |

## 色彩研究与标定参考

- [Hasselblad 自然色彩解决方案](https://www.hasselblad.com/learn/hasselblad-natural-colour-solution/)介绍了 HNCS 的设计目标。NORD 是独立实现，未包含哈苏专有查找表。
- 富士人像及日光照片标定参考了 gregt 的 [Mobile01 对拍记录](https://www.mobile01.com/topicdetail.php?f=547&t=7239081)和[配套相册](https://www.flickr.com/photos/greg_tsai/albums/72177720332713949)。
- OPPO 日光街景及日光照片标定参考了 James Artaius 在 [Digital Camera World 发布的对拍](https://www.digitalcameraworld.com/cameras/mirrorless-cameras/can-a-200mp-phone-outshoot-a-100mp-camera)。

应用包含拟合参数、采样色值和验证结果。仓库未分发上述对拍原图，也不授予对第三方文章、照片或商标的使用权。

「平直 sRGB」曲线来自对[哈苏 X 系列官方样片](https://www.hasselblad.com/learn/sample-images/x-system/)及 [raw.pixls.us](https://raw.pixls.us/) 编号 6565–6568 的独立测量。[研究记录及复算脚本](research/README.md)列出文件来源、数据处理和验证限制。

[离线回归样本](research/bench/)仅包含从哈苏官网 X 系列样片取得的数值及其来源，未附原始照片。文件链接及页面署名见 [sources.json](research/bench/sources.json)。
