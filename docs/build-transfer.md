# 玩法交换格式 v1

[管理端与命令行操作](../README.md#玩法备份与恢复)共用 [build_transfer.py](../backend/app/services/build_transfer.py)。适用于 v7 及以上数据库。数据库内部仍使用整数主键，已有详情页地址不受本次迁移影响。跨库新建的玩法可能分配不同的本地 ID。

## 文件示例

以下示例用于解释字段。导出为 UTF-8 JSON，按原库 ID 升序排列，不写导出时间、账户、日志和图片。阶段顺序和各列表顺序保留。

```json
{
  "schema_version": 1,
  "season": "规程",
  "builds": [
    {
      "uuid": "03158b15-171b-4fe9-85de-c02c356530fd",
      "name": "示例玩法",
      "required_covenants": [{"name": "炎", "count": 3}],
      "recommended_covenants": [{"name": "投资人", "count": null}],
      "required_operators": ["云迹"],
      "assist_operators": [],
      "recommended_strategies": [],
      "recommended_equipment": [],
      "stages": [
        {
          "name": "开局",
          "start_round": 1,
          "end_round": 3,
          "recommended_level": 2,
          "operators": ["云迹"],
          "assist_operators": [],
          "core_operators": ["云迹"],
          "description": ""
        }
      ],
      "description": null,
      "notes": null,
      "source_platform": null,
      "source_url": null,
      "is_enabled": true
    }
  ]
}
```

## 校验与写入

- 文件内 UUID 必须唯一。与目标库 UUID 相同的玩法支持跳过、覆盖或另存副本。改名保留 UUID，覆盖会替换所有玩法字段，保留本地主键及 UUID。
- 盟约、局内干员、策略、装备按各自表中的名称精确匹配。外援按全量干员名称匹配并校验当前资格。导入使用已发布资料，未发布的草稿不参与匹配。
- 盟约人数为正整数或 null。阶段回合、商店等级、核心干员、外援和链接沿用管理端保存校验。包括待跳过项在内，任一玩法未通过校验都会阻止整批写入。修正后重新预览。
- 每批最多 10000 条。导入共用一个 SQLite 写事务，逐条写入 source 为 import 的变更日志。命令行导入没有管理员 ID。覆盖备份为修改前的完整 SQLite 文件，含管理数据，仅供本地恢复。

## 管理端接口

均需要管理员会话及 X-Ark 请求头。命令行直接操作本机数据库。

| 请求 | 用途 |
| --- | --- |
| POST /api/admin/builds/export | 提交 `{}` 导出全部或 `{"ids":[1,2]}` 导出指定记录 |
| POST /api/admin/builds/import | 提交 `document`（整个 JSON 对象）与 `mode`（skip、overwrite 或 copy），返回预计写入数量、重复项、错误和预览摘要 token |
| POST /api/admin/builds/import | 再次提交相同数据并附上 token。服务端重新计算写入计划，若覆盖对象或计划有变化则返回 409，需重新预览 |
