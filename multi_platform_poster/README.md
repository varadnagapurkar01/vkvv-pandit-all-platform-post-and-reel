# 🚀 VKVV Pandit - One-Click Multi-Platform Image & Post Publisher

॥ श्री स्वामी समर्थ ॥
॥ श्री गणेशाय नमः ॥

एकच क्लिकवर कोणत्याही प्रतिमेचे (Single Image किंवा Carousel/Album) विश्लेषण करून **Instagram, Facebook, LinkedIn, X (Twitter), Reddit, Pinterest आणि Threads** वर पोस्ट करणारी संपूर्ण स्वयंचलित यंत्रणा!

---

## 🌟 वैशिष्ट्ये (Key Features)

1. **Gemini Multimodal AI द्वारे प्लॅटफॉर्म-विशिष्ट कॅप्शन्स:**
   - एकाच इमेजचे विश्लेषण करून **LinkedIn** साठी व्यावसायिक, **Instagram** साठी आकर्षक, **X (Twitter)** साठी २८० अक्षरांपेक्षा लहान, आणि **Facebook** साठी फॅमिली/कम्युनिटी स्टोरी आपोआप तयार होते.
2. **स्मार्ट इमेज ऑप्टिमायझर (Pillow):**
   - आपोआप EXIF orientation दुरुस्त करतो.
   - RGBA/PNG फाईल्सना सोशल मीडिया सुसंगत RGB JPEG मध्ये रूपांतरित करतो.
3. **AWS S3 हाय-स्पीड इमेज होस्टिंग:**
   - Meta Graph API (Instagram & Facebook) आणि Pinterest साठी २४ तासांची Presigned URL आपोआप जनरेट करतो.
4. **क्रेडेन्शियल-सुरक्षित डिझाईन (Graceful Skip):**
   - ज्या प्लॅटफॉर्म्सचे कीज अजून उपलब्ध नाहीत (उदा. Reddit, X, LinkedIn), तिथे प्रोग्राम क्रॅश न होता `[SKIPPED]` दाखवून पुढे जातो. जशा कीज तुम्ही `.env` मध्ये टाकाल, तसे ते प्लॅटफॉर्म्स लगेच सक्रिय होतात!

---

## 🛠️ वापर कसा करायचा? (How to Use)

### पद्धत १: ड्रॅग आणि ड्रॉप (सर्वात सोपे - Windows Batch File)
* तुमचा कोणताही फोटो घ्या आणि थेट **`post_image.bat`** वर **ड्रॅग आणि ड्रॉप** करा!
* स्क्रीनवर तुम्हाला विचारले जाईल:
  * `[1]` थेट सर्व प्लॅटफॉर्म्सवर पोस्ट करा.
  * `[2]` फक्त AI कॅप्शन्स आणि प्रिव्ह्यू पहा (सेफ टेस्ट).

### पद्धत २: टर्मिनल / कमांड लाइन
```bash
# १. स्टेटस तपासा (कोणते प्लॅटफॉर्म्स तयार आहेत)
python post_now.py --status

# २. सेफ टेस्ट (कॅप्शन प्रिव्ह्यू - पोस्ट न करता)
python post_now.py --image "path/to/your_photo.jpg" --preview

# ३. थेट पोस्टिंग (Instagram, Facebook व इतर सर्व ॲक्टिव्ह प्लॅटफॉर्म्सवर)
python post_now.py --image "path/to/your_photo.jpg"

# ४. मल्टिपल इमेजेस (Carousel / Album)
python post_now.py --images "photo1.jpg" "photo2.jpg"

# ५. विशिष्ट संदर्भ किंवा टॅग्स जोडून
python post_now.py --image "photo.jpg" --context "मार्गशीर्ष गुरुवार महालक्ष्मी व्रत"
```

---

## 🔑 प्लॅटफॉर्म्स कीज कसे ॲड करायचे?

तुमच्या मुख्य `.env` फाईलमध्ये खालील विभाग आधीच तयार करून ठेवण्यात आला आहे:

```env
# LinkedIn (https://www.linkedin.com/developers/)
LINKEDIN_ACCESS_TOKEN=
LINKEDIN_AUTHOR_URN=

# X / Twitter (https://developer.x.com/)
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_ACCESS_TOKEN=
TWITTER_ACCESS_TOKEN_SECRET=

# Reddit (https://www.reddit.com/prefs/apps)
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USERNAME=
REDDIT_PASSWORD=
REDDIT_DEFAULT_SUBREDDIT=

# Pinterest (https://developers.pinterest.com/)
PINTEREST_ACCESS_TOKEN=
PINTEREST_BOARD_ID=

# Threads (https://developers.facebook.com/)
THREADS_ACCESS_TOKEN=
THREADS_USER_ID=
```

तुम्हाला जशा चाव्या मिळतील तशा फक्त वरील रिकामा जागी पेस्ट करा. सेव्ह केल्यावर सिस्टीम त्या प्लॅटफॉर्मवर आपोआप पोस्ट करणे सुरू करेल!
