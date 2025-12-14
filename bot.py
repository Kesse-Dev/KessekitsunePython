#bot.py 
import os
import discord
import inspect
from govee import GoveeClient, Colors
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

intents = discord.Intents.default()

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
GUILD = os.getenv('DISCORD_GUILD')
GOVEE = os.getenv('GOVEE_API_KEY')

# for testing purposes, restricts the bot commands to a specific guild
GUILD_ID = discord.Object(id=939683298706325525)

client = commands.Bot(command_prefix="!", intents=intents)

async def maybe_await(value):
    if inspect.isawaitable(value):
        return await value
    return value

@client.event
async def on_ready():

    #sync commands to a specific guild for testing
    try:
        GUILD_ID = discord.Object(id=939683298706325525)
        synced = await client.tree.sync(guild=GUILD_ID)
        print(f'Synced {len(synced)} commands to guild {GUILD_ID.id}')
    except Exception as e:
        print(f"Failed to sync commands: {e}")
              
    for guild in client.guilds:
        if guild.name == GUILD:
            break

    #prints login and guild info
    print(f'Logged in as {client.user} in guild: {guild.name}(id: {guild.id})')    

    #prints members in voice channels
    members = '\n - '.join([member.name for member in guild.members])
    print(f'Guild Members:\n - {members}')

#-------#
# Govee #
#-------#

# Initialize client
Gclient = GoveeClient(
    api_key=(GOVEE),
    prefer_lan=True
)

devices = Gclient.discover_devices()
light2 = Gclient.get_device("Smart LED Bulb")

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

# Ping command
@client.tree.command(name="ping", description="Pings the bot for response", guild=GUILD_ID)
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f'Pong {interaction.user.mention}!')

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

# sets the scene for the main LED bulb
#@client.tree.command(name="scene", description="Control main LED bulb scenes.", guild=GUILD_ID)
#@app_commands.describe(scene="Choose a scene")
#@app_commands.choices(scene=SCENE_CHOICES)
#async def scene(interaction: discord.Interaction, color: str):
#    await interaction.response.defer()  # in case Govee ops take time

#self note: client.tree.command(name="ping", description="Pings the bot for response", guild=GUILD_ID)
#remove guild=GUILD_ID to make command global

client.run(TOKEN)