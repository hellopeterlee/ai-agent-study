"""第 44 步：为有副作用的工具增加幂等、事务和回滚。"""

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from schemas import SyncChatRequest


@dataclass(frozen=True)
class Order:
    order_id: str
    user_id: str
    item: str


@dataclass
class OrderService:
    """用内存结构模拟订单表、幂等表和 outbox。"""

    orders: dict[str, Order] = field(default_factory=dict)
    idempotency: dict[str, Order] = field(default_factory=dict)
    outbox: list[str] = field(default_factory=list)

    def create_order(
        self,
        idempotency_key: str,
        user_id: str,
        item: str,
        *,
        fail_after_write: bool = False,
    ) -> Order:
        """相同幂等键只创建一次；中途失败时恢复快照。"""

        if idempotency_key in self.idempotency:
            return self.idempotency[idempotency_key]
        orders_before = self.orders.copy()
        outbox_before = self.outbox.copy()
        try:
            order = Order(str(uuid4()), user_id, item)
            self.orders[order.order_id] = order
            if fail_after_write:
                raise RuntimeError("模拟发送通知前失败")
            self.outbox.append(f"order.created:{order.order_id}")
            self.idempotency[idempotency_key] = order
            return order
        except Exception:
            self.orders = orders_before
            self.outbox = outbox_before
            raise


def run(model: Any, request: SyncChatRequest) -> None:
    """演示重复请求不重复创建订单，以及失败后回滚。"""

    del model, request
    print("\n=== 第 44 步：工具幂等、事务与回滚 ===")
    service = OrderService()
    first = service.create_order("request-1", "user-a", "LangChain 课程")
    second = service.create_order("request-1", "user-a", "LangChain 课程")
    print(f"重复请求得到同一个订单: {first.order_id == second.order_id}")
    try:
        service.create_order("request-fail", "user-a", "课程", fail_after_write=True)
    except RuntimeError as exc:
        print(f"失败后已回滚: {exc}")
    print(f"订单数: {len(service.orders)}，Outbox 数: {len(service.outbox)}")
