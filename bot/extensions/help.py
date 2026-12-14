from typing import List, Optional, Literal
from fuzzywuzzy import process, fuzz
from operator import itemgetter

import discord
from discord import app_commands
from discord.ext import commands
from loguru import logger

from .. import TheBot

HELP_DESCRIPTION = """
**/help**: Displays this message\n
**/item find**: Finds the item's ingame stats\n
**/item list**: Finds a list of items containing a given string\n
**/item set**: Build a set given a list of IDs\n
**/mob find**: Finds the mob's ingame stats\n
**/mob list**: Finds a list of mobs containing a given string\n
**/mob deck**: Finds a mob's deck\n
**/mob calc**: Calculate damage against a mob\n
**/spell find**: Finds the spell as shown in the files\n
**/spell list**: Finds a list of spells containing a given string\n
**/pet find**: Finds the pet as shown in the files\n
**/pet list**: Finds a list of pets containing a given string\n
**/fish find**: Finds the fish as shown in the files\n
**/fish list**: Finds a list of fish containing a given string\n
**/statcaps find**: Gives the stat caps for a given school and level\n
**/statcaps scale**: Scales given stats given school and levels\n
**/calc**: Calculate damage in Wizard101\n
"""

class Help(commands.Cog):
    def __init__(self, bot: TheBot):
        self.bot = bot

    @app_commands.command(name="help", description="Provides a list of commands Kimerith WindHammer can do")
    async def find(
        self, 
        interaction: discord.Interaction, 
    ):
        embed = discord.Embed(
            title=f"Kimerith WindHammer's commands",
            color=discord.Color.dark_blue(),
            description=HELP_DESCRIPTION,
        )

        await interaction.response.send_message(embed=embed)

        



async def setup(bot: TheBot):
    await bot.add_cog(Help(bot))
