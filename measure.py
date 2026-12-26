from dotenv import load_dotenv
load_dotenv()

from groq import Groq
import agent

client = Groq()


def prompt_tokens(messages, tools=None):
    kwargs = dict(model=agent.MODEL, messages=messages, max_tokens=5)
    if tools:
        kwargs["tools"] = tools
    return client.chat.completions.create(**kwargs).usage.prompt_tokens


question = [{"role": "user", "content": "Hi"}]
with_system = [{"role": "system", "content": agent.SYSTEM}] + question

print("Question only:   ", prompt_tokens(question))
print("+ system prompt: ", prompt_tokens(with_system))
print("+ tool list:     ", prompt_tokens(with_system, agent.TOOLS))