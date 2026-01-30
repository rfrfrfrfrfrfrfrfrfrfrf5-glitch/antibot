import discord
from discord.ext import commands
from discord import app_commands
import json
import os

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='/', intents=intents)

ALLOWED_ROLE_ID = None
CONFIG_FILE = 'bot_config.json'

BRAINROT_WORDS = [
    'skibidi', 'rizz', 'sigma', 'gyatt', 'fanum tax', 
    'ohio', 'griddy', 'bussin', 'no cap', 'fr fr',
    'sheesh', 'slay', 'mid', 'based', 'cringe',
    'L + ratio', 'touch grass', 'cope', 'mewing'
]

def load_config():
    global ALLOWED_ROLE_ID
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
            ALLOWED_ROLE_ID = config.get('allowed_role_id')

def save_config():
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump({'allowed_role_id': ALLOWED_ROLE_ID}, f, ensure_ascii=False, indent=2)

@bot.event
async def on_ready():
    load_config()
    print(f'Бот {bot.user} готов к работе!')
    try:
        synced = await bot.tree.sync()
        print(f'Синхронизировано {len(synced)} команд')
    except Exception as e:
        print(f'Ошибка синхронизации команд: {e}')

@bot.tree.command(name="role", description="Установить роль для просмотра скрытых сообщений")
@app_commands.describe(role="Роль, которая сможет видеть отфильтрованные сообщения")
async def set_role(interaction: discord.Interaction, role: discord.Role):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ У вас нет прав администратора для использования этой команды!",
            ephemeral=True
        )
        return
    
    global ALLOWED_ROLE_ID
    ALLOWED_ROLE_ID = role.id
    save_config()
    
    await interaction.response.send_message(
        f"✅ Роль {role.mention} теперь может видеть отфильтрованные сообщения!",
        ephemeral=True
    )

def has_allowed_role(member: discord.Member) -> bool:
    if ALLOWED_ROLE_ID is None:
        return False
    return any(role.id == ALLOWED_ROLE_ID for role in member.roles)

def contains_brainrot(text: str) -> bool:
    text_lower = text.lower()
    return any(word.lower() in text_lower for word in BRAINROT_WORDS)

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    await bot.process_commands(message)
    
    if contains_brainrot(message.content):
        try:
            await message.delete()
            
            if ALLOWED_ROLE_ID:
                role = message.guild.get_role(ALLOWED_ROLE_ID)
                if role:
                    embed = discord.Embed(
                        title="🚫 Отфильтрованное сообщение",
                        description=f"**Автор:** {message.author.mention}\n**Канал:** {message.channel.mention}",
                        color=discord.Color.orange()
                    )
                    embed.add_field(
                        name="Содержимое:",
                        value=message.content[:1024],
                        inline=False
                    )
                    embed.set_footer(text=f"ID автора: {message.author.id}")
                    embed.timestamp = message.created_at
                    
                    await message.channel.send(
                        content=f"{role.mention} Было удалено сообщение с запрещённым контентом:",
                        embed=embed,
                        delete_after=30
                    )
            
            try:
                await message.author.send(
                    f"⚠️ Ваше сообщение в канале {message.channel.mention} было удалено, "
                    f"так как содержит запрещённые слова (брейнрот-контент)."
                )
            except discord.Forbidden:
                pass
                
        except discord.Forbidden:
            print(f"Нет прав на удаление сообщения в {message.channel}")
        except Exception as e:
            print(f"Ошибка при обработке сообщения: {e}")

@bot.tree.command(name="check_role", description="Проверить текущую установленную роль")
async def check_role(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ У вас нет прав администратора для использования этой команды!",
            ephemeral=True
        )
        return
    
    if ALLOWED_ROLE_ID:
        role = interaction.guild.get_role(ALLOWED_ROLE_ID)
        if role:
            await interaction.response.send_message(
                f"✅ Текущая роль для просмотра: {role.mention}",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "⚠️ Роль была установлена, но больше не существует. Установите новую роль.",
                ephemeral=True
            )
    else:
        await interaction.response.send_message(
            "ℹ️ Роль ещё не установлена. Используйте /role для установки.",
            ephemeral=True
        )

@bot.tree.command(name="add_word", description="Добавить слово в список запрещённых")
@app_commands.describe(word="Слово для добавления в фильтр")
async def add_word(interaction: discord.Interaction, word: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ У вас нет прав администратора для использования этой команды!",
            ephemeral=True
        )
        return
    
    if word.lower() not in [w.lower() for w in BRAINROT_WORDS]:
        BRAINROT_WORDS.append(word)
        await interaction.response.send_message(
            f"✅ Слово '{word}' добавлено в фильтр!",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            f"⚠️ Слово '{word}' уже в списке запрещённых!",
            ephemeral=True
        )

@bot.tree.command(name="list_words", description="Показать список запрещённых слов")
async def list_words(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ У вас нет прав администратора для использования этой команды!",
            ephemeral=True
        )
        return
    
    words_list = ", ".join(BRAINROT_WORDS)
    embed = discord.Embed(
        title="📋 Список запрещённых слов",
        description=words_list,
        color=discord.Color.blue()
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)

TOKEN = 'MTQ2NjcyNDQ0Mzg3NDM5ODM1NA.GuExR7.vLOHD-fkY_Epy3hkKhrT65CiQqdAzEvjHNzOv0'
bot.run(TOKEN)