import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("GROQ_API_KEY environment variable is not set.")

client = Groq(api_key=my_api_key)

model = os.getenv("GROQ_MODEL_ID")
role = "user"
prompt = "Explain ai Agents in 60 words"
message = {"role": role, "content": prompt}
messages = [message]

response = client.chat.completions.create(model=model, messages=messages)
# print(response)

print("#########################################")

answer = response.choices[0].message.content
print(answer)
