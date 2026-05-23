FIELD_LABELS = {
    "item_name": "标题",
    "bullet_point1": "五点1",
    "product_description": "商品描述",
    "generic_keywords": "ST关键词",
    "item_sku": "SKU",
    "parent_child": "父子体",
    "parent_sku": "父体SKU",
    "color_name": "颜色",
    "size_name": "尺码",
}


def label_for(field_name: str) -> str:
    return FIELD_LABELS.get(field_name, field_name)
