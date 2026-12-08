# Prarthana by VKVV Pandit (प्रार्थना बाय VKVV पंडित)

॥ श्री स्वामी समर्थ ॥
॥ श्री गणेशाय नमः ॥

एक पूर्णपणे स्वयंचलित (Fully Automated), विश्वासू आणि सोपी YouTube Live Streaming प्रणाली.
दररोज ठरलेल्या वेळेवर (उदा. US East सकाळी 06:30 वाजता) प्री-रेकॉर्ड केलेला प्रार्थना व्हिडिओ YouTube वर Live stream केला जातो, व्हिडिओ संपल्यावर stream आपोआप पूर्ण होते, सुंदर शीर्षक आणि वर्णन सेट होते, पहिली कमेंट पोस्ट होते आणि सिस्टीम स्वच्छपणे बंद होते. Setup नंतर माणसाचा कोणताही हात लावण्याची गरज नाही!

---

## 📁 फोल्डर स्ट्रक्चर (Folder Structure)

हा संपूर्ण प्रोजेक्ट स्वतंत्र (Self-contained) आहे:

```
Prarthana by VKVV Pandit/
├── config.yaml          # मुख्य सेटिंग्ज (व्हिडिओ पाथ, तारीख, स्लॉट्स)
├── description.txt      # YouTube व्हिडिओ वर्णनाचा साचा (Template)
├── first_comment.txt    # पहिल्या कमेंटचा साचा (Template)
├── main.py              # मुख्य प्रोग्राम आणि टाइमर रनर
├── show_schedule.py     # वेळापत्रक (Schedule table) दाखवणारी छोटी स्क्रिप्ट
├── auth_setup.py        # YouTube खात्याची एकवेळ परवानगी (OAuth re-auth)
├── youtube_streamer.py  # YouTube API आणि FFmpeg द्वारे थेट प्रक्षेपण
├── alerts.py            # WhatsApp आणि Email अलर्ट्स
├── setup.sh             # Oracle Cloud Ubuntu VM साठी वन-क्लिक सेटअप स्क्रिप्ट
├── requirements.txt     # Python पॅकेजेस
├── .env                 # सिक्रेट कीज आणि टोकन्स (Git मध्ये कधीही टाकू नका!)
├── .env.example         # .env चा नमुना
├── .gitignore           # सिक्रेट्स सुरक्षित ठेवणारी फाईल
├── credentials/         # client_secret.json आणि token.pickle
└── videos/              # प्रार्थना व्हिडिओ फाईल्स (उदा. atharvashirsha.mp4)
```

---

## 🔑 १. एक-वेळ YouTube परवानगी (One-Time Re-Authentication)

आपल्या जुन्या प्रोजेक्टमधील Google `client_secret.json` आधीच या फोल्डरमध्ये कॉपी करण्यात आली आहे. 
परंतु, जुन्या टोकनमध्ये फक्त व्हिडिओ अपलोड करण्याची परवानगी होती. Live Streaming आणि First Comment पोस्ट करण्यासाठी YouTube ची **Live + Force-SSL** परवानगी लागते.

### ही स्टेप फक्त एकदाच करा:
आपल्या कॉम्प्युटरवर टर्मिनल उघडा आणि हा कमांड चालवा:
```bash
python auth_setup.py
```
- तुमच्या कॉम्प्युटरवर Google Login ची विंडो आपोआप उघडेल.
- **VKVV Pandit** चे YouTube खाते निवडा आणि परवानगी द्या (Allow).
- नवीन टोकन `credentials/token.pickle` मध्ये आपोआप सेव्ह होईल.
- आता सिस्टीम Live Stream करण्यासाठी १००% तयार आहे!

*(जर तुम्ही थेट Linux Server वर असाल, तर `python auth_setup.py --headless` चालवून स्क्रीनवर आलेली लिंक ब्राउझरमध्ये उघडून कोड पेस्ट करू शकता).*

---

## 🎥 २. व्हिडिओ कसा बदलायचा? (How to Change Video Path)

जेव्हा तुम्हाला नवीन प्रार्थनेचा व्हिडिओ लावायचा असेल, तेव्हा फक्त एकच फाईल बदलायची आहे: **`config.yaml`**.

1. तुमचा नवीन व्हिडिओ `videos/` फोल्डरमध्ये ठेवा (उदा. `videos/shree_sukta.mp4`).
2. `config.yaml` फाईल उघडा आणि सर्वात वरच्या भागात फक्त `video_path` आणि `video_name` बदला:

```yaml
video:
  # फक्त ही एकच ओळ बदला:
  video_path: "videos/shree_sukta.mp4"
  video_name: "Shree Sukta Pathan"
```

बस! सर्व स्लॉट्स आपोआप हाच नवीन व्हिडिओ वापरतील. कोडमध्ये काहीही बदल करण्याची गरज नाही.

---

## 🌍 ३. नवीन स्लॉट कसा सुरु किंवा बंद करायचा? (How to Enable / Disable a Slot)

`config.yaml` मध्ये जगातील ४ मुख्य विभागांचे स्लॉट्स आधीच तयार आहेत:
1. **US East + Canada** (सकाळी 06:30 New York वेळ = भारतामध्ये संध्याकाळी 05:00 IST)
2. **UK** (सकाळी 07:00 London वेळ = भारतामध्ये दुपारी 12:30 IST)
3. **US West** (सकाळी 06:30 Los Angeles वेळ = भारतामध्ये रात्री 08:00 IST)
4. **Gulf** (सकाळी 06:00 Dubai वेळ = भारतामध्ये सकाळी 07:30 IST)

### स्लॉट सुरु (Active) करण्यासाठी:
`config.yaml` उघडा आणि त्या स्लॉटखाली `enabled: true` करा.

### स्लॉट बंद (Inactive) करण्यासाठी:
त्या स्लॉटखाली `enabled: false` करा.

सध्या फक्त **US East + Canada** हा स्लॉट `enabled: true` आहे, बाकी सर्व तयार ठेवून `false` केलेले आहेत.

---

## 🕒 ४. वेळापत्रक पाहणे (Show Schedule)

वेळापत्रक कोणत्याही वेळी पाहण्यासाठी हा सोपा कमांड चालवा:
```bash
python show_schedule.py
```
हा कमांड स्क्रीनवर सुंदर तक्ता दाखवतो:

| region | local time | India time | enabled | video path |
|---|---|---|---|---|
| US East + Canada | 06:30 America/New_York | 05:00 PM IST | true | videos/atharvashirsha.mp4 |
| UK | 07:00 Europe/London | 12:30 PM IST | false | videos/atharvashirsha.mp4 |
| US West | 06:30 America/Los_Angeles | 08:00 PM IST | false | videos/atharvashirsha.mp4 |
| Gulf | 06:00 Asia/Dubai | 07:30 AM IST | false | videos/atharvashirsha.mp4 |

Daylight Saving Time (DST) चे गणित Python चे `zoneinfo` आपोआप करते, त्यामुळे हिवाळा असो वा उन्हाळा, भारतीय वेळ नेहमी अचूक दिसते!

---

## 🧪 ५. टेस्टिंग कसे करायचे? (How to Test)

तुम्ही तुमच्या मशीनवर ३ पद्धतींनी टेस्ट करू शकता:

### अ) सेफ ड्राय-रन (Safe Dry-Run) — YouTube ला हात न लावता:
```bash
python main.py --dry-run
```
यात शीर्षक, दिवस, तारीख, वर्णन, पहिली कमेंट, आणि FFmpeg चा कमांड बरोबर तयार होतोय का हे तपासले जाते. यात YouTube वर काहीही तयार होत नाही.

### ब) प्रत्यक्ष १-मिनिटांची टेस्ट (Live Test-Now):
```bash
python main.py --test-now
```
यात YouTube वर एक **Unlisted (असूचीबद्ध)** ब्रॉडकास्ट तयार होतो, १ मिनिटाचा व्हिडिओ स्ट्रीम होतो, ब्रॉडकास्ट संपतो, आणि पहिली कमेंट पडते. हे Unlisted असल्यामुळे तुमच्या Subscribers ना नोटिफिकेशन जात नाही!

### क) पूर्ण लाईव्ह रन (Full Scheduled Run):
```bash
python main.py --wait-and-run
```
हा ठरलेल्या स्लॉटच्या वेळेपर्यंत थांबतो आणि अचूक सेकंदाला पब्लिक लाईव्ह ब्रॉडकास्ट सुरू करतो.

---

## ☁️ ६. Oracle Cloud Always Free Ubuntu VM वर डिप्लॉयमेंट

1. तुमचे **Prarthana by VKVV Pandit** फोल्डर Oracle Cloud VM वर कॉपी करा (उदा. `scp` किंवा Git द्वारे).
2. VM च्या टर्मिनलमध्ये फोल्डरमध्ये जा:
   ```bash
   cd "Prarthana by VKVV Pandit"
   ```
3. सेटअप स्क्रिप्ट एक्झिक्युटेबल करा आणि चालवा:
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```
4. `setup.sh` खालील गोष्टी आपोआप करतो:
   - Ubuntu वर `ffmpeg`, `python3`, `pip`, `venv` इन्स्टॉल करतो.
   - Python virtual environment बनवून dependencies इन्स्टॉल करतो.
   - Systemd Service (`prarthana.service`) आणि Timer (`prarthana.timer`) तयार करतो.
   - स्लॉट वेळेच्या १० मिनिटे आधी टाइमर सुरू होऊन अचूक वेळेवर लाईव्ह ब्रॉडकास्ट सुरू होते.

### उपयुक्त VM कमांड्स:
- टाइमर स्टेटस पाहणे: `systemctl status prarthana.timer`
- पुढील शेड्युल कधी आहे: `systemctl list-timers prarthana.timer`
- लाईव्ह लॉग्स पाहणे: `journalctl -u prarthana.service -f`

---

## ⚠️ ७. महत्त्वाच्या सूचना आणि ट्रबलशूटिंग (Important Troubleshooting)

1. **"Live not enabled yet, takes up to 24 hours":**
   - जर YouTube चॅनेलवर यापूर्वी कधीही Live Streaming केले नसेल, तर YouTube पहिल्यांदा Live Stream चालू करण्यासाठी २४ तासांचा व्हेरिफिकेशन वेळ घेतो.
   - अशा वेळी घाबरू नका. एकदा YouTube ने चॅनेलवर Live सुरू केले की ही सिस्टीम अखंड चालू राहील.
2. **व्हिडिओ फॉरमॅट:**
   - जर व्हिडिओ आधीच **H.264 व्हिडिओ + AAC ऑडिओ** असेल, तर सिस्टीम `-c copy` वापरून संगणकावर लोड न टाकता थेट stream करते.
   - जर वेगळा फॉरमॅट असेल, तरीही काळजी नाही — सिस्टीम आपोआप त्याला 1080p H.264 मध्ये 2-second keyframes सह re-encode करून पाठवते.
3. **इंटरनेट किंवा FFmpeg ड्रॉप झाल्यास:**
   - सिस्टीम ५ सेकंद थांबून पुन्हा stream जोडण्याचा प्रयत्न करते. नवीन broadcast तयार न करता त्याच प्रवाहाला पुन्हा जोडते.
   - तरीही अडचण आल्यास Meta WhatsApp आणि Email द्वारे त्वरित अलर्ट पाठवला जातो.

॥ अवधूत चिंतन श्री गुरुदेव दत्त ॥
