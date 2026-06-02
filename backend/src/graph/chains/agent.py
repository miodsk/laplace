from src.config import settings
from langchain_deepseek import ChatDeepSeek

llm = ChatDeepSeek(
    api_key=settings.DEEPSEEK_API_KEY,
    model='deepseek-v4-flash',
    temperature=0.2,
    extra_body={"thinking": {"type": "disabled"}}
)
