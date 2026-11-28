import os
import discord
from flask import Flask
from threading import Thread
import yt_dlp

# --- سيرفر الويب لإبقاء البوت حياً ---
app = Flask('')

@app.route('/')
def home():
    return "Music Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# --- إعدادات البوت ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
client = discord.Client(intents=intents)

YDL_OPTIONS = {'format': 'bestaudio/best', 'noplaylist': 'True', 'default_search': 'ytsearch'}
FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}

current_volume = 0.5

@client.event
async def on_ready():
    print(f'تم تسجيل دخول بوت الأغاني بنجاح باسم: {client.user}')

@client.event
async def on_message(message):
    global current_volume

    if message.author == client.user:
        return

    content = message.content.strip()

    # أمر التشغيل الإنجليزي لتفادي مشاكل الحروف العربية: p [اسم الأغنية]
    if content.startswith('p '):
        song_name = content[2:].strip()
        if not song_name:
            await message.channel.send('⚠️ اكتب اسم الأغنية بعد حرف p، مثال: `p 505`')
            return

        if not message.author.voice:
            await message.channel.send('❌ يجب أن تدخل إلى الروم الصوتية أولاً لكي أستطيع الدخول معك!')
            return

        voice_channel = message.author.voice.channel
        voice_client = message.guild.voice_client

        if voice_client is None:
            voice_client = await voice_channel.connect()
        elif voice_client.channel != voice_channel:
            await voice_client.move_to(voice_channel)

        if voice_client.is_playing():
            voice_client.stop()

        msg = await message.channel.send(f'🔍 جاري البحث عن: **{song_name}** ...')

        try:
            with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
                info = ydl.extract_info(f"ytsearch:{song_name}", download=False)['entries'][0]
                url = info['url']
                title = info['title']

            source = discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS)
            transformed_source = discord.PCMVolumeTransformer(source, volume=current_volume)
            voice_client.play(transformed_source)
            
            await msg.edit(content=f'🎶 يشتغل الآن: **{title}**\n🔊 مستوى الصوت: `{int(current_volume * 100)}%`')
        except Exception as e:
            await msg.edit(content=f'❌ حدث خطأ أثناء محاولة تشغيل الأغنية.')
            print(e)

    elif content == 'توقف':
        voice_client = message.guild.voice_client
        if voice_client and voice_client.is_connected():
            voice_client.stop()
            await voice_client.disconnect()
            await message.channel.send('⏹️ تم إيقاف التشغيل وخروج البوت من الروم الصوتية.')
        else:
            await message.channel.send('⚠️ البوت غير متصل بأي روم صوتية حالياً.')

keep_alive()
client.run(os.environ.get('TOKEN'))