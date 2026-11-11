# 产品主题池字段

候选主题记录：中文名、EnglishName、目标买家、场景、搜索意图、证据、优先级和风险。

候选阶段不预留 SKU。主题被确认后由 `$etsy-theme-analysis` 调用公共原子预留脚本，再创建 `<SKU>_<EnglishName>`。不得从索引文字手工推算下一个 SKU。
