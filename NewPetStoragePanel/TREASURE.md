# 精灵仓库寻宝修复

本分支以当前仓库 `master` 的 NewPetStoragePanel 工程为基础，仅移植此前仓库模块的寻宝相关修改，不覆盖原项目的其他逻辑或美术素材。

## 行为
- 在仓库内选中可寻宝精灵时恢复寻宝入口；按状态切换原生「开始寻宝」「放弃寻宝」「完成寻宝」按钮及剩余时间/完成标识。
- 开始前检查仓库全部精灵（而非当前搜索结果）的 4 只并行上限，并查询每日 10 次的限制，确认后才发起。
- 放弃寻宝前确认；确认时再次检查所选精灵与寻宝状态，防止切换目标后误操作。
- 继续沿用原 `PetStorageTreasureHelper` 的 1130 协议：开始=0，放弃=1，完成=2；成功后使用既有列表刷新流程。
- 每日限制查询对应目标，超时、关闭面板时清除监听与计时器。

## 原生资源与重新发布

`src/_assets/assets.swf` 已增加来自历史 `NewPetStoragePanel.swf` 的确切 17 个原生矢量、文本、按钮和影片剪辑字符定义（18 个 SWF 标签），并在原精灵信息剪辑中追加 4 个放置标签。仅重映射新字符 ID，原素材、时间轴及布局其余标签保持原样。不使用截屏或位图替代按钮。

历史来源：`thiswahaha-bot/seer2-origin-as3@17dddd7` 的仓库面板 SWF（Git blob `6296e639d138de877f6803cc480da11da1b89a26`）。

原始 `assets.fla` 未改动；现有 AS3 `Embed` 从 `assets.swf` 读取资源。如果在 Adobe Animate 中重新发布 FLA，请在编译 AS3 模块前，从仓库根目录执行：

```sh
python3 NewPetStoragePanel/tools/patch_treasure_assets.py
python3 NewPetStoragePanel/tools/patch_treasure_assets.py --check
```

脚本不需要第三方 Python 依赖，重复运行不会添加重复符号。若原始按钮位置、深度或素材结构改动而无法安全追加，脚本会报错，需重新核对放置；不会静默覆盖原素材。新资源被维护为可重放的原生 SWF 补丁，而不是声称已修改 Animate 的 FLA 源工程。

## 核验
- 已核验历史新增原生字符的使用关系、ID 重映射、放置层级与 SWF 解压结构；补丁重复执行不改变任何字节。
- 原资源除目标剪辑的 4 个放置外均保留，AS3 只改仓库寻宝逻辑与上限判断。
- 尚未在 AIR SDK / Adobe Animate 环境完整编译，也未在实服进行开始、放弃、领取及不同状态的联调。
