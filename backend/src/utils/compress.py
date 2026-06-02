from langchain_core.messages import SystemMessage, HumanMessage, AIMessage


def estimate_tokens(text: str) -> int:
    """Estimate token count. Chinese ~1.5 chars/token, English ~4 chars/token."""
    if not text:
        return 0
    # Simple heuristic: average 2 chars per token for mixed content
    return len(text) // 2


def get_message_content(msg) -> str:
    """Extract content from a message."""
    if hasattr(msg, 'content'):
        if isinstance(msg.content, str):
            return msg.content
        elif isinstance(msg.content, list):
            # Handle content blocks
            return " ".join(str(block) for block in msg.content)
    return ""


def should_compress(messages: list, max_tokens: int = 900_000) -> bool:
    """Check if messages exceed token threshold."""
    total_tokens = sum(estimate_tokens(get_message_content(msg)) for msg in messages)
    return total_tokens > max_tokens


def compress_messages(
        messages: list,
        keep_recent: int = 10,
        max_tokens: int = 900_000,
        llm=None,
) -> list:
    """
    Compress messages when token count exceeds threshold.
    
    Strategy:
    1. Keep the first system message (if any)
    2. Summarize old messages using LLM
    3. Keep recent messages intact
    """
    if not should_compress(messages, max_tokens):
        return messages

    # Separate system messages
    system_msgs = [msg for msg in messages if isinstance(msg, SystemMessage)]
    non_system_msgs = [msg for msg in messages if not isinstance(msg, SystemMessage)]

    if len(non_system_msgs) <= keep_recent:
        return messages

    # Split old and recent
    old_messages = non_system_msgs[:-keep_recent]
    recent_messages = non_system_msgs[-keep_recent:]

    # Generate summary
    summary = generate_summary(old_messages, llm)

    # Reconstruct: system messages + summary + recent messages
    result = []
    result.extend(system_msgs)
    result.append(SystemMessage(content=f"[对话历史摘要] {summary}"))
    result.extend(recent_messages)

    return result


def generate_summary(messages: list, llm=None) -> str:
    """Generate a summary of old messages."""
    if not messages:
        return ""

    # Build conversation text
    conversation = []
    for msg in messages:
        content = get_message_content(msg)
        if not content:
            continue
        if isinstance(msg, HumanMessage):
            conversation.append(f"用户: {content}")
        elif isinstance(msg, AIMessage):
            conversation.append(f"助手: {content}")
        elif isinstance(msg, SystemMessage):
            conversation.append(f"系统: {content}")

    if not conversation:
        return ""

    conversation_text = "\n".join(conversation)

    # If LLM is available, use it for better summary
    if llm:
        try:
            summary_prompt = f"""请用中文简洁地总结以下对话的要点，保留关键信息和用户偏好：

{conversation_text}"""
            response = llm.invoke([HumanMessage(content=summary_prompt)])
            return response.content
        except Exception as e:
            print(f"Summary generation failed: {e}")

    return conversation_text
