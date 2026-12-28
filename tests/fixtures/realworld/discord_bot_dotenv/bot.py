import os

import discord
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("BOT_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


@client.event
async def on_message(message):
    if message.author != client.user and message.content == "!hello":
        await message.channel.send("Hello!")


if token is None:
    print("No BOT_TOKEN found in the .env file")
elif token == "paste-your-token-here":
    print("The .env file was read. Put your real token in it to go online.")
else:
    client.run(token)
