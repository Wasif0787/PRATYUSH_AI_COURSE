import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from time import sleep

load_dotenv()

my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("GROQ_API_KEY environment variable is not set.")

client = Groq(api_key=my_api_key)

model = os.getenv("GROQ_MODEL_ID")


jd = """"
We are hiring a Backend Python Developer.

Requirements:
- Strong Python
- FastAPI or Django
- PostgreSQL
- Docker
- AWS
- REST APIs
- 2+ years of experience
"""

resume = """
Name: Rahul Sharma

Experience:
3 years as a Software Developer.

Skills:
Python, FastAPI, MySQL, Docker,
REST APIs, Git

Projects:
Built a food delivery backend using
FastAPI and MySQL.

Deployed applications using Docker.
"""


def ask_llm(system_prompt, user_prompt):
    sys_msg = {"role": "system", "content": system_prompt}
    user_msg = {"role": "user", "content": user_prompt}
    messages = [sys_msg, user_msg]
    response = client.chat.completions.create(model=model, messages=messages)
    answer = response.choices[0].message.content
    return answer


def step1_resume_extractor(RESUME):
    print("Step 1")
    # extract skills from resume
    SYYSTEM_PROMPT = """"
        You are a professional HR assistant. Extract the skills from the candidates resume provided.
        Only return the skills no other information. Do not invent any skillsby yourself.
        Output Format:
        Skills should be separated by commas. Just return comma separated skills do not return any other filler information
    """

    USER_PROMPT = f""""
        Extract the skills from this resume
        {RESUME}
    """

    return ask_llm(SYYSTEM_PROMPT, USER_PROMPT)


def step2_JD_extract(JD):
    print("Step 2")
    # extract skills from job description
    SYYSTEM_PROMPT = """"
        You are a professional HR assistant. Extract the skills from the Job description  provided.
        Only return the skills no other information. Do not invent any skills by yourself.
        Output Format:
        Skills should be separated by commas. Just return comma separated skills do not return any other filler information
    """

    USER_PROMPT = f""""
        Extract the skills from this job description
        {JD}
    """

    return ask_llm(SYYSTEM_PROMPT, USER_PROMPT)


def step3_match(JD, Candidate):
    print("Step 3")
    SYSTEM_PROMPT = """"
        You are a professional HR assistant. compare the skills of candidate and the skills required in the JD and produce a final score between 1 and 100. also produce a short verdict whther the candidate is a good fit for the role.
        OUTPUT_FORMAT:
        Score: <score>
        Verdict: <verdict>
    """

    USER_PROMPT = f"""
        Compare and match the skills
        JD:
        {JD}
        Candidate:
        {Candidate}
    """
    return ask_llm(SYSTEM_PROMPT, USER_PROMPT)


candideate = step1_resume_extractor(resume)
print(candideate)
sleep(2)
job_description = step2_JD_extract(jd)
print(job_description)
sleep(2)
match_score = step3_match(jd, candideate)
print(match_score)
