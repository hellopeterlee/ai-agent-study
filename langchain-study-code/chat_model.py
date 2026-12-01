"""聊天模型适配器。"""

from langchain.chat_models import init_chat_model

from settings import get_settings


def create_model():
    """根据项目配置创建 DeepSeek 聊天模型。"""

    model_setting = get_settings().model_setting
    return init_chat_model(
        model=model_setting.model_name,
        model_provider="deepseek",
        base_url=model_setting.model_url,
        api_key=model_setting.model_key,
        extra_body={"thinking": {"type": model_setting.thinking}},
    )
