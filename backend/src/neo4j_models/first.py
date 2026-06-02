from neomodel import (
    AsyncStructuredNode,
    StringProperty,
    IntegerProperty,
    AsyncRelationshipTo,
    AsyncRelationshipFrom
)


class Product(AsyncStructuredNode):
    # 定义属性
    uid = StringProperty(unique_index=True, required=True)
    name = StringProperty(required=True)
    price = IntegerProperty(default=0)

    # 关系：被哪些用户购买（指向用户的方向：被动被购买）
    bought_by = AsyncRelationshipFrom('User', 'BOUGHT')


class User(AsyncStructuredNode):
    uid = StringProperty(unique_index=True, required=True)
    name = StringProperty()

    # 关系：用户购买了哪些商品（主动发出）
    # 第一个参数是目标节点类名（字符串形式可避免循环导入）
    # 第二个参数是 Neo4j 中的关系类型名称
    buys = AsyncRelationshipTo('Product', 'BOUGHT')

    # 关系：用户关注了哪些用户
    follows = AsyncRelationshipTo('User', 'FOLLOWS')
