import os
import discord
from flask import Flask
from threading import Thread
import yt_dlp

# --- إعداد سيرفر الويب لإبقاء البوت حياً (للاستضافة المجانية) ---
app = Flask('')

@app.route('/')
def home():
    return "Music Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# --- إعدادات البوت والـ Intents ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
client = discord.Client(intents=intents)

# إعدادات جلب الصوت من يوتيوب
YDL_OPTIONS = {'format': 'bestaudio/best', 'noplaylist': 'True', 'default_search': 'ytsearch'}
FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}

# متغير لحفظ مستوى الصوت الافتراضي (0.5 تعني 50%)
current_volume = 0.5

# الآيدي الخاص بالروم الصوتية المخصصة للأغاني
ALLOWED_VOICE_CHANNEL_ID = 1575579709171826752  

@client.event
async def on_ready():
    print(f'تم تسجيل دخول بوت الأغاني بنجاح باسم: {client.user}')

@client.event
async def on_message(message):
    global current_volume

    # تجاهل رسائل البوت نفسة لمنع التداخل
    if message.author == client.user:
        return

    content = message.content.strip()

    # --- أمر المساعدة الخاص ببوت الأغاني ---
    if content == '!help':
        help_msg = (
            "**🎵 قائمة أوامر بوت الأغاني:**\n"
            "• `ش [اسم الأغنية]` : لتشغيل أغنية (مثال: `ش 505`) [في الروم المخصصة فقط]\n"
            "• `توقف` : لإيقاف الأغنية وخروج البوت\n"
            "• `صوت [رقم من 1 إلى 100]` : للتحكم في مستوى الصوت (مثال: `صوت 80`)\n"
            "• `ارفع` : لزيادة الصوت 10%\n"
            "• `نقص` : لخفض الصوت 10%"
        )
        await message.channel.send(help_msg)

    # --- أوامر الأغاني والتحكم ---
    
    # 1. أمر التشغيل: ش [اسم الأغنية]
    if content.startswith('ش '):
        song_name = content[2:].strip()
        if not song_name:
            await message.channel.send('⚠️ اكتب اسم الأغنية بعد حرف ش، مثال: `ش 505`')
            return

        # التأكد أن المستخدم داخل روم صوتية
        if not message.author.voice:
            await message.channel.send('❌ يجب أن تدخل إلى الروم الصوتية أولاً لكي أستطيع الدخول معك!')
            return

        voice_channel = message.author.voice.channel

        # التحقق من أن المستخدم في الروم الصوتية المخصصة فقط
        if voice_channel.id != ALLOWED_VOICE_CHANNEL_ID:
            await message.channel.send('❌ عذراً، مسموح بتشغيل الأغاني في الروم الصوتية المخصصة فقط!')
            return

        voice_client = message.guild.voice_client

        # دخول البوت للروم الصوتية أو الانتقال إليها
        if voice_client is None:
            voice_client = await voice_channel.connect()
        elif voice_client.channel != voice_channel:
            await voice_client.move_to(voice_channel)

        # إيقاف أي أغنية تعمل حالياً قبل تشغيل الجديدة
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

    # 2. أمر الإيقاف: توقف
    elif content == 'توقف':
        voice_client = message.guild.voice_client
        if voice_client and voice_client.is_connected():
            voice_client.stop()
            await voice_client.disconnect()
            await message.channel.send('⏹️ تم إيقاف التشغيل وخروج البوت من الروم الصوتية.')
        else:
            await message.channel.send('⚠️ البوت غير متصل بأي روم صوتية حالياً.')

    # 3. التحكم بالصوت برقم محدد: صوت 80
    elif content.startswith('صوت '):
        voice_client = message.guild.voice_client
        if voice_client and voice_client.source:
            parts = content.split()
            if len(parts) == 2 and parts[1].isdigit():
                vol = int(parts[1])
                if 1 <= vol <= 100:
                    current_volume = vol / 100.0
                    voice_client.source.volume = current_volume
                    await message.channel.send(f'🔊 تم ضبط مستوى الصوت على: **{vol}%**')
                else:
                    await message.channel.send('⚠️ يرجى اختيار رقم بين 1 و 100.')
        else:
            await message.channel.send('⚠️ لا توجد أغنية تعمل حالياً للتحكم بصوتها.')

    # 4. رفع الصوت تدريجياً: ارفع
    elif content == 'ارفع':
        voice_client = message.guild.voice_client
        if voice_client and voice_client.source:
            current_volume = min(1.0, current_volume + 0.1)
            voice_client.source.volume = current_volume
            await message.channel.send(f'🔊 تم رفع الصوت إلى: **{int(current_volume * 100)}%**')

    # 5. خفض الصوت تدريجياً: نقص
    elif content == 'نقص':
        voice_client = message.guild.voice_client
        if voice_client and voice_client.source:
            current_volume = max(0.1, current_volume - 0.1)
            voice_client.source.volume = current_volume
            await message.channel.send(f'🔉 تم خفض الصوت إلى: **{int(current_volume * 100)}%**')

# تشغيل سيرفر الويب والبوت معاً
keep_alive()
client.run(os.environ.get('TOKEN'))