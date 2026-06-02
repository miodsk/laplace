from typing import Optional
from decimal import Decimal  # 处理金钱建议使用 Decimal
from sqlmodel import SQLModel, Field, Relationship


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    age: int = Field()

    # --- 新增字段 ---

    # 1. 家庭地址：
    address: Optional[str] = Field(default=None, max_length=255)

    # 2. 毕业院校：
    school: Optional[str] = Field(default=None, index=True)

    # 3. 账户余额：
    balance: Decimal = Field(
        default=0.0,
        max_digits=10,
        decimal_places=2,
        sa_column_kwargs={"server_default": "0.0"}  # 数据库层面的默认值
    )
    # 4： 配偶
    partner_id: Optional[int] = Field(default=None, foreign_key="user.id")

    partner: Optional["User"] = Relationship(
        sa_relationship_kwargs={"remote_side": "User.id"}
    )
