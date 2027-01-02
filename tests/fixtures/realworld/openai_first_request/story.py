from openai import OpenAI

client = OpenAI()

answer = client.responses.create(
    model="your-model-name",
    input="Tell me a two-line story about a lighthouse.",
)
print(answer.output_text)
