# guide.json 输入

UTF-8 JSON，独立保存在用户项目。字段示例只展示结构，不代表真实记录：

```json
{
  "guideId": "place-bird-study",
  "title": "某地鸟种预习",
  "place": "某地",
  "heading": "认识下一只鸟。",
  "intro": "出发前，先熟悉它们的模样。",
  "regions": [],
  "seenListAvailable": true,
  "sourceNote": "查询日期、实际范围和窗口；用户材料日期限制；已见清单日期与分类限制。",
  "birds": [{
    "code": "comkin1",
    "name": "普通翠鸟",
    "scientific": "Alcedo atthis",
    "taxonOrder": 100,
    "isNew": false,
    "areas": [],
    "records": [],
    "source": "观鸟记录中心补充",
    "supplement": true,
    "url": "https://ebird.org/species/comkin1?siteLanguage=zh_CN",
    "photo": {
      "url": "https://public-photo-host/photo.jpg",
      "author": "真实作者",
      "license": "cc-by",
      "source": "https://public-photo-host/photo-detail",
      "taxon": "Alcedo atthis"
    }
  }]
}
```

taxonOrder 必须是真实官方序号，示例100仅占位演示，不能拿它作真实分类值。code 唯一。isNew 为布尔，须基于已见比对；没有已见清单时 seenListAvailable=false，页面展示完整集合并禁用开关。guideId 为小写英文、数字和连字符，更新同一图鉴保留该值；它决定进度存储和导入身份。

多区域 regions 如 ["苍山", "洱海"]，areas 仅使用其中标签；区域未知保持 []，仅“全部”可见。单鸟点 regions=[]。records 可为空；有证据时对象结构为 {"date":"2026-11-19","site":"公开鸟点名","locId":"L123"}；不要添加私人精确位置。taxonomyNote 可选，用于旧学名／父种链接／待核实说明。

可在输入同目录放 seen-overrides.json：

```json
{"comkin1":{"seen":true,"source":"用户明确确认","confirmedAt":"YYYY-MM-DD"}}
```

构建自动优先应用 seen=true 的更正。使用其他路径可加 --overrides /absolute/file.json。完整数据保留已见鸟，仅改变 isNew。
