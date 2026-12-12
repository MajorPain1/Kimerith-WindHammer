from typing import List, Optional, Literal
from fuzzywuzzy import process, fuzz
from operator import itemgetter
from random import choice
import re

import discord
from discord import app_commands, DMChannel, PartialMessageable
from discord.ext import commands
from loguru import logger

from ..database import StatObject, _SCHOOLS_STR
from .. import TheBot, database, emojis
from ..menus import ItemView


FIND_STAT_CAPS_QUERY = """
SELECT * FROM statcaps WHERE level = ? AND school = ?;
"""

STAT_STRING_DICT = {
    # Base Stats
    "P": f" {emojis.PIP}",
    "PP": f" {emojis.POWER_PIP}",
    "HP": f" {emojis.HEALTH}",
    "M": f" {emojis.MANA}",
    "PPC": f"% {emojis.POWER_PIP} Chance",
    "SHAD": f" {emojis.SHADOW_PIP_STAT} Rating",
    "ARCH": f" {emojis.ARCHMASTERY} Rating",
    "OUT": f"% {emojis.OUTGOING}",
    "INC": f"% {emojis.INCOMING}",
    # Accuracy
    "BA": f"% {emojis.BALANCE}{emojis.ACCURACY}",
    "DA": f"% {emojis.DEATH}{emojis.ACCURACY}",
    "FA": f"% {emojis.FIRE}{emojis.ACCURACY}",
    "IA": f"% {emojis.ICE}{emojis.ACCURACY}",
    "LA": f"% {emojis.LIFE}{emojis.ACCURACY}",
    "MA": f"% {emojis.MYTH}{emojis.ACCURACY}",
    "SA": f"% {emojis.STORM}{emojis.ACCURACY}",
    # Pierce
    "BP": f"% {emojis.BALANCE}{emojis.PIERCE}",
    "DP": f"% {emojis.DEATH}{emojis.PIERCE}",
    "FP": f"% {emojis.FIRE}{emojis.PIERCE}",
    "IP": f"% {emojis.ICE}{emojis.PIERCE}",
    "LP": f"% {emojis.LIFE}{emojis.PIERCE}",
    "MP": f"% {emojis.MYTH}{emojis.PIERCE}",
    "SP": f"% {emojis.STORM}{emojis.PIERCE}",
    # Block
    "BB": f" {emojis.BALANCE}{emojis.BLOCK}",
    "DB": f" {emojis.DEATH}{emojis.BLOCK}",
    "FB": f" {emojis.FIRE}{emojis.BLOCK}",
    "IB": f" {emojis.ICE}{emojis.BLOCK}",
    "LB": f" {emojis.LIFE}{emojis.BLOCK}",
    "MB": f" {emojis.MYTH}{emojis.BLOCK}",
    "SB": f" {emojis.STORM}{emojis.BLOCK}",
    # Crit
    "BC": f" {emojis.BALANCE}{emojis.CRIT}",
    "DC": f" {emojis.DEATH}{emojis.CRIT}",
    "FC": f" {emojis.FIRE}{emojis.CRIT}",
    "IC": f" {emojis.ICE}{emojis.CRIT}",
    "LC": f" {emojis.LIFE}{emojis.CRIT}",
    "MC": f" {emojis.MYTH}{emojis.CRIT}",
    "SC": f" {emojis.STORM}{emojis.CRIT}",
    # Damage
    "BD": f"% {emojis.BALANCE}{emojis.DAMAGE}",
    "DD": f"% {emojis.DEATH}{emojis.DAMAGE}",
    "FD": f"% {emojis.FIRE}{emojis.DAMAGE}",
    "ID": f"% {emojis.ICE}{emojis.DAMAGE}",
    "LD": f"% {emojis.LIFE}{emojis.DAMAGE}",
    "MD": f"% {emojis.MYTH}{emojis.DAMAGE}",
    "SD": f"% {emojis.STORM}{emojis.DAMAGE}",
    # Pserve
    "BS": f" {emojis.BALANCE}{emojis.PIP_CONVERSION}",
    "DS": f" {emojis.DEATH}{emojis.PIP_CONVERSION}",
    "FS": f" {emojis.FIRE}{emojis.PIP_CONVERSION}",
    "IS": f" {emojis.ICE}{emojis.PIP_CONVERSION}",
    "LS": f" {emojis.LIFE}{emojis.PIP_CONVERSION}",
    "MS": f" {emojis.MYTH}{emojis.PIP_CONVERSION}",
    "SS": f" {emojis.STORM}{emojis.PIP_CONVERSION}",
    # Resist
    "BR": f"% {emojis.BALANCE}{emojis.RESIST}",
    "DR": f"% {emojis.DEATH}{emojis.RESIST}",
    "FR": f"% {emojis.FIRE}{emojis.RESIST}",
    "IR": f"% {emojis.ICE}{emojis.RESIST}",
    "LR": f"% {emojis.LIFE}{emojis.RESIST}",
    "MR": f"% {emojis.MYTH}{emojis.RESIST}",
    "SR": f"% {emojis.STORM}{emojis.RESIST}",
    "R": f"% {emojis.RESIST}"
}

STAT_INDEX = {key: i for i, key in enumerate(STAT_STRING_DICT)}

STAT_PATTERN = re.compile(r"^(\d+)([A-Za-z]+)$")

def split_stat(text):
    match = STAT_PATTERN.match(text.strip())
    if not match:
        raise ValueError(f"Invalid stat string: {text!r}")
    return match.group(1), match.group(2).upper()


class StatCaps(commands.GroupCog, name="statcaps"):
    def __init__(self, bot: TheBot):
        self.bot = bot

    async def fetch_stat_cap(self, level: int, school: str) -> List[tuple]:
        async with self.bot.db.execute(FIND_STAT_CAPS_QUERY, (level,school,)) as cursor:
            return await cursor.fetchall()

    async def build_stat_cap_embed(self, row) -> discord.Embed:
        level = row[0]
        school = row[1]
        max_pips = row[2]
        max_power_pips = row[3]
        max_health = row[4]
        max_mana = row[5]
        ppc = row[6]
        shad_rating = row[7]
        archmastery = row[8]
        outgoing = row[9]
        incoming = row[10]

        b_acc = row[11]
        d_acc = row[12]
        f_acc = row[13]
        i_acc = row[14]
        l_acc = row[15]
        m_acc = row[16]
        s_acc = row[17]

        b_ap = row[18]
        d_ap = row[19]
        f_ap = row[20]
        i_ap = row[21]
        l_ap = row[22]
        m_ap = row[23]
        s_ap = row[24]

        b_block = row[25]
        d_block = row[26]
        f_block = row[27]
        i_block = row[28]
        l_block = row[29]
        m_block = row[30]
        s_block = row[31]

        b_crit = row[32]
        d_crit = row[33]
        f_crit = row[34]
        i_crit = row[35]
        l_crit = row[36]
        m_crit = row[37]
        s_crit = row[38]

        b_damage = row[39]
        d_damage = row[40]
        f_damage = row[41]
        i_damage = row[42]
        l_damage = row[43]
        m_damage = row[44]
        s_damage = row[45]

        b_pserve = row[46]
        d_pserve = row[47]
        f_pserve = row[48]
        i_pserve = row[49]
        l_pserve = row[50]
        m_pserve = row[51]
        s_pserve = row[52]

        b_resist = row[53]
        d_resist = row[54]
        f_resist = row[55]
        i_resist = row[56]
        l_resist = row[57]
        m_resist = row[58]
        s_resist = row[59]

        accuracy = [
            f"{b_acc}{STAT_STRING_DICT["BA"]}",
            f"{d_acc}{STAT_STRING_DICT["DA"]}",
            f"{f_acc}{STAT_STRING_DICT["FA"]}",
            f"{i_acc}{STAT_STRING_DICT["IA"]}",
            f"{l_acc}{STAT_STRING_DICT["LA"]}",
            f"{m_acc}{STAT_STRING_DICT["MA"]}",
            f"{s_acc}{STAT_STRING_DICT["SA"]}",
        ]

        pierce = [
            f"{b_ap}{STAT_STRING_DICT["BP"]}",
            f"{d_ap}{STAT_STRING_DICT["DP"]}",
            f"{f_ap}{STAT_STRING_DICT["FP"]}",
            f"{i_ap}{STAT_STRING_DICT["IP"]}",
            f"{l_ap}{STAT_STRING_DICT["LP"]}",
            f"{m_ap}{STAT_STRING_DICT["MP"]}",
            f"{s_ap}{STAT_STRING_DICT["SP"]}",
        ]

        block = [
            f"{b_block}{STAT_STRING_DICT["BB"]}",
            f"{d_block}{STAT_STRING_DICT["DB"]}",
            f"{f_block}{STAT_STRING_DICT["FB"]}",
            f"{i_block}{STAT_STRING_DICT["IB"]}",
            f"{l_block}{STAT_STRING_DICT["LB"]}",
            f"{m_block}{STAT_STRING_DICT["MB"]}",
            f"{s_block}{STAT_STRING_DICT["SB"]}",
        ]

        crit = [
            f"{b_crit}{STAT_STRING_DICT["BC"]}",
            f"{d_crit}{STAT_STRING_DICT["DC"]}",
            f"{f_crit}{STAT_STRING_DICT["FC"]}",
            f"{i_crit}{STAT_STRING_DICT["IC"]}",
            f"{l_crit}{STAT_STRING_DICT["LC"]}",
            f"{m_crit}{STAT_STRING_DICT["MC"]}",
            f"{s_crit}{STAT_STRING_DICT["SC"]}",
        ]

        damage = [
            f"{b_damage}{STAT_STRING_DICT["BD"]}",
            f"{d_damage}{STAT_STRING_DICT["DD"]}",
            f"{f_damage}{STAT_STRING_DICT["FD"]}",
            f"{i_damage}{STAT_STRING_DICT["ID"]}",
            f"{l_damage}{STAT_STRING_DICT["LD"]}",
            f"{m_damage}{STAT_STRING_DICT["MD"]}",
            f"{s_damage}{STAT_STRING_DICT["SD"]}",
        ]

        pserve = [
            f"{b_pserve}{STAT_STRING_DICT["BS"]}",
            f"{d_pserve}{STAT_STRING_DICT["DS"]}",
            f"{f_pserve}{STAT_STRING_DICT["FS"]}",
            f"{i_pserve}{STAT_STRING_DICT["IS"]}",
            f"{l_pserve}{STAT_STRING_DICT["LS"]}",
            f"{m_pserve}{STAT_STRING_DICT["MS"]}",
            f"{s_pserve}{STAT_STRING_DICT["SS"]}",
        ]

        resist = [
            f"{b_resist}{STAT_STRING_DICT["BR"]}",
            f"{d_resist}{STAT_STRING_DICT["DR"]}",
            f"{f_resist}{STAT_STRING_DICT["FR"]}",
            f"{i_resist}{STAT_STRING_DICT["IR"]}",
            f"{l_resist}{STAT_STRING_DICT["LR"]}",
            f"{m_resist}{STAT_STRING_DICT["MR"]}",
            f"{s_resist}{STAT_STRING_DICT["SR"]}",
        ]

        extra = [
            f"{ppc}{STAT_STRING_DICT["PPC"]}",
            f"{shad_rating}{STAT_STRING_DICT["SHAD"]}",
            f"{archmastery}{STAT_STRING_DICT["ARCH"]}",
            f"{outgoing}{STAT_STRING_DICT["OUT"]}",
            f"{incoming}{STAT_STRING_DICT["INC"]}",
            f"+{max_pips}{STAT_STRING_DICT["P"]}",
            f"+{max_power_pips}{STAT_STRING_DICT["PP"]}",
        ]

        embed = (
            discord.Embed(
                color=database.make_school_color(school),
                description=f"{max_health} {emojis.HEALTH}    {max_mana} {emojis.MANA}",
            )
            .set_author(name=f"Level {level} {_SCHOOLS_STR[school-2]}", icon_url=database.translate_school(school).url)
            .add_field(name="Damage", value="\n".join(damage))
            .add_field(name="Resist", value="\n".join(resist))
            .add_field(name="Accuracy", value="\n".join(accuracy))
            .add_field(name="Critical", value="\n".join(crit))
            .add_field(name="Block", value="\n".join(block))
            .add_field(name="Pierce", value="\n".join(pierce))
            .add_field(name="Pip Conserve", value="\n".join(pserve))
            .add_field(name="Extra", value="\n".join(extra))
        )

        return embed

    async def build_scale_embed(self, current_cap_row, target_cap_row, stat_string: str) -> discord.Embed:
        current_level = current_cap_row[0]
        target_level = target_cap_row[0]
        school = current_cap_row[1]
        
        stat_string_list = stat_string.upper().split(" ")
        before_list = []
        after_list = []
        
        for stat in stat_string_list:
            try:
                param, identifier = split_stat(stat)
            except ValueError:
                continue
            
            if identifier.endswith("R"):
                identifier = "SR"
            
            index = STAT_INDEX[identifier]+2
            percentage = float(param) / float(current_cap_row[index])
            if percentage > 1.0: percentage = 1.0
            scaled_param = int(round(percentage * float(target_cap_row[index])))
            
            if identifier.endswith("R"):
                identifier = "R"
            
            emoji_display = STAT_STRING_DICT[identifier]
            before_list.append(f"{param}{emoji_display}")
            after_list.append(f"{scaled_param}{emoji_display}")

        embed = (
            discord.Embed(
                color=database.make_school_color(school),
            )
            .set_author(name=f"Scaling {_SCHOOLS_STR[school-2]} Level {current_level}->{target_level}", icon_url=database.translate_school(school).url)
            .add_field(name="Before", value="\n".join(before_list))
            .add_field(name="After", value="\n".join(after_list))
        )

        return embed

    @app_commands.command(name="find", description="Finds a stat cap by level and school")
    async def find(
        self, 
        interaction: discord.Interaction, 
        level: int,
        school: Literal["Fire", "Ice", "Storm", "Myth", "Life", "Death", "Balance"],
    ):
        level = int(level/10)*10
        await interaction.response.defer()
        
        if type(interaction.channel) is DMChannel or type(interaction.channel) is PartialMessageable:
            logger.info("{} requested stat caps for '{}' '{}'", interaction.user.name, level, school)
        else:
            logger.info("{} requested stat caps for '{}' '{}' in channel #{} of {}", interaction.user.name, level, school, interaction.channel.name, interaction.guild.name)
        
        if level >= 10 and level <= 190:
            rows = await self.fetch_stat_cap(level=level, school=(_SCHOOLS_STR.index(school)+2))
        
            view = ItemView([await self.build_stat_cap_embed(row) for row in rows])
            await view.start(interaction)
        else:
            embed = discord.Embed(description="Level Range must be between 10 to 180").set_author(name=f"Unknown Stat Cap", icon_url=emojis.UNIVERSAL.url)
            await interaction.followup.send(embed=embed)

    @app_commands.command(name="scale", description="Scales stats from one level band to another")
    @app_commands.describe(stat_string="R, P, PP, HP, M, PPC, SHAD, ARCH, OUT, INC; School 1st char, Stat 2nd char EX: 160BD is 160 Balance Damage")
    async def scale(
        self, 
        interaction: discord.Interaction,
        current_level: int,
        target_level: int,
        school: Literal["Fire", "Ice", "Storm", "Myth", "Life", "Death", "Balance"],
        stat_string: str = "",
    ):
        current_level = int(current_level/10)*10
        target_level = int(target_level/10)*10
        await interaction.response.defer()
        
        if type(interaction.channel) is DMChannel or type(interaction.channel) is PartialMessageable:
            logger.info("{} requested stat cap scaling for '{}'->'{}' '{}'", interaction.user.name, current_level, target_level, school)
        else:
            logger.info("{} requested stat cap scaling for '{}'->'{}' '{}' in channel #{} of {}", interaction.user.name, current_level, target_level, school, interaction.channel.name, interaction.guild.name)
        
        if current_level >= 10 and current_level <= 190 and target_level >= 10 and target_level <= 190:
            current_cap_rows = await self.fetch_stat_cap(level=current_level, school=(_SCHOOLS_STR.index(school)+2))
            target_cap_rows = await self.fetch_stat_cap(level=target_level, school=(_SCHOOLS_STR.index(school)+2))
        
            embed = await self.build_scale_embed(current_cap_rows[0], target_cap_rows[0], stat_string)
            await interaction.followup.send(embed=embed)
        
        else:
            embed = discord.Embed(description="Level Range must be between 10 to 190").set_author(name=f"Unknown Stat Cap", icon_url=emojis.UNIVERSAL.url)
            await interaction.followup.send(embed=embed)




async def setup(bot: TheBot):
    await bot.add_cog(StatCaps(bot))
