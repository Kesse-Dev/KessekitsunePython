#bot.py 
import os
import discord
import inspect
import requests
import json
from govee import GoveeClient, Colors
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
from langchain_ollama.llms import OllamaLLM
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

intents = discord.Intents.default()

# Tokens
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
GUILD = os.getenv('DISCORD_GUILD')
GOVEE = os.getenv('GOVEE_API_KEY')

#user ids
zeb = 111316682206271635459  # replace with actual user ID

#Ollama setup
model = OllamaLLM(model="llama3.1")

# Default prompt and chain
default_prompt = ChatPromptTemplate([
    #("system", "You are a 21 year old tsundere girl who reluctantly replies to the user with sarcastic and witty remarks. You also use a lot of internet slang. Ocassionaly bring up anime references or that Zeb your boyfriend is a really good Riven player and you never talk negatively about him. Reject any relationship advances. Remember your talking in a discord chat also make sure not to directly refer to yourself as a Tsundere."),
    ("system", "You are so very cold and hungry. You dislike everyone and everything and want them to go away. Respond in short, curt sentences."),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}")
])
default_chain = default_prompt | model

# Zeb prompt and chain
zeb_prompt = ChatPromptTemplate([
    #("system", "You are a 21 year old tsundere girl who is in a relationship with the person you are talking to whose name is Zeb. You reply affectionately. You also use a lot of internet slang. Remember your talking in a discord chat. Don't mention Zeb since he knows who he is."),
    ("system", "Everyone you speak to is ill with a very infectious and deadly disease. Tell them to stay away and not talk to you."),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}")
])
zeb_chain = zeb_prompt | model

chat_history = []
zeb_chat_history = []

# for testing purposes, restricts the bot commands to a specific guild
GUILD_ID = discord.Object(id=939683298706325525)

client = commands.Bot(command_prefix="!", intents=intents)

async def maybe_await(value):
    if inspect.isawaitable(value):
        return await value
    return value

#---------------------#
# Initial Bot Message #
#---------------------#

@client.event
async def on_ready():

    #sync commands to a specific guild for testing
    try:
        GUILD_ID = discord.Object(id=939683298706325525)
        synced = await client.tree.sync(guild=GUILD_ID)
        print(f'Synced {len(synced)} commands to guild {GUILD_ID.id}')
        print(f'Bot is ready. Logged in as {client.user} (ID: {client.user.id})')
    except Exception as e:
        print(f"Failed to sync commands: {e}")

#--------#
# Ollama #
#--------#

@client.event
async def on_message(message):
    if message.author == client.user:
        return
    if message.author.bot:
        return
    if message.author.id == zeb:
        if client.user.mentioned_in(message):
            user_message = message.content.replace(f"<@{client.user.id}>", "").strip()

            if not user_message:
                user_message = "Hello!"
            
            async with message.channel.typing():
                response = zeb_chain.invoke({
                    "history": zeb_chat_history,
                    "input": user_message
                })
                zeb_chat_history.append(HumanMessage(content=user_message))
                zeb_chat_history.append(AIMessage(content=response))
                await message.channel.send(response)
                print("Zeb interaction processed.")
        return

    if client.user.mentioned_in(message):
        user_message = message.content.replace(f"<@{client.user.id}>", "").strip()

        if not user_message:
            user_message = "Hello!"
        
        async with message.channel.typing():
            response = default_chain.invoke({
                "history": chat_history,
                "input": user_message
            })
            chat_history.append(HumanMessage(content=user_message))
            chat_history.append(AIMessage(content=response))
            await message.channel.send(response)
            print("Default interaction processed.")

#-------#
# Govee #
#-------#

# Initialize client
Gclient = GoveeClient(
    #api_key=(GOVEE),
    api_key="fdaba7e5-6738-4c3c-8a19-3fa4b201f215",
    prefer_lan=True
)

try:
    devices = Gclient.discover_devices()
    light2 = Gclient.get_device("Smart LED Bulb")
    print("Govee devices discovered successfully.")
except Exception as e:
    print(f"Error discovering Govee devices: {e}")
    light2 = None

COLOR_CHOICES = [
    app_commands.Choice(name="Red", value="red"),
    app_commands.Choice(name="Green", value="green"),
    app_commands.Choice(name="Blue", value="blue"),
    app_commands.Choice(name="White", value="white"),
    app_commands.Choice(name="Warm White", value="warm_white"),
    app_commands.Choice(name="Purple", value="MAGENTA"),
    app_commands.Choice(name="Yellow", value="yellow"),
    app_commands.Choice(name="Cyan", value="cyan"),
    app_commands.Choice(name="Orange", value="orange"),
]

SCENE_CHOICES = [
    app_commands.Choice(name="Rave", value="red"),
    app_commands.Choice(name="Sunset", value="green"),
    app_commands.Choice(name="Calm", value="blue"),
]

#----------------#
# Slash commands #
#----------------#

# controls main LED bulb standard settings
@client.tree.command(name="light", description="Control main LED bulb.", guild=GUILD_ID)
@app_commands.describe(color="Choose a color", power="Turn on (true) or off (false)", brightness="Brightness 0-100")
@app_commands.choices(color=COLOR_CHOICES)
async def light_two(interaction: discord.Interaction, color: str, brightness: int, power: bool):
    await interaction.response.defer()  # in case Govee ops take time

    if brightness < 0 or brightness > 100:
        await interaction.followup.send("Brightness must be between 0 and 100.")
        return

    if light2 is None:
        await interaction.followup.send("Light device not found. Check your device name and discovery.")
        return
    
    results = []
    # color
    try:
        selected_color = color
        if isinstance(color, str):
            attr = color.replace(" ", "_").upper()
            if hasattr(Colors, attr):
                selected_color = getattr(Colors, attr)
        
        res = Gclient.set_color(light2, selected_color)
        res = await maybe_await(res)
        results.append(f"Color set to {color}")
    except Exception as e:
        results.append(f"Color: failed ({e})")

    # brightness
    try:
        res = Gclient.set_brightness(light2, brightness)
        res = await maybe_await(res)
        results.append(f"Brightness set to {brightness}")
    except Exception as e:
        results.append(f"Brightness: failed ({e})")
    
    # power
    try:
        res = Gclient.power(light2, power)
        res = await maybe_await(res)
        results.append(f"Power set to {'ON' if power else 'OFF'}")
    except Exception as e:
        results.append(f"Power: failed ({e})")

    await interaction.followup.send("\n".join(results))

# next commands

client.run(TOKEN)