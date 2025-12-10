# SD3 Converter - ממיר לוגליג ל-Hy-Tek

<div align="center">

![שחייני הנגב](web/logo.png)

**ממיר קבצי תחרויות שחייה מפורמט לוגליג לפורמט SD3 של Hy-Tek Meet Manager**

[![Build Windows](https://github.com/YOUR_USERNAME/sd3-converter/actions/workflows/build-windows.yml/badge.svg)](https://github.com/YOUR_USERNAME/sd3-converter/actions/workflows/build-windows.yml)

</div>

---

## 📥 הורדה

### Windows
1. עבור ל-[Releases](../../releases)
2. הורד את `SD3-Converter-Windows.zip`
3. חלץ את הקובץ
4. הפעל `SD3-Converter.exe`

**לא נדרשת התקנה!**

---

## ✨ תכונות

- 🖥️ ממשק משתמש מודרני בעברית
- 📁 גרירה ושחרור קבצים
- 📅 בחירת תאריך מלוח שנה
- ✅ בדיקות תקינות אוטומטיות
- 🔍 חיפוש וסינון בתצוגה מקדימה
- 🔄 עובד באופן עצמאי - ללא אינטרנט

---

## 📋 שימוש

### שלב 1: העלאת קבצים
העלה את שלושת קבצי הלוגליג:
- `Lstconc.txt` - רשימת מתחרים
- `Lstrace.txt` - רשימת מקצים
- `Lststart.txt` - סדר הזנקה

### שלב 2: פרטי התחרות
- שם התחרות
- מקום/בריכה
- עיר
- תאריך
- סוג בריכה (25מ'/50מ')

### שלב 3: תצוגה מקדימה
- בדיקת נתונים
- אזהרות על בעיות
- חיפוש שחיינים/מקצים

### שלב 4: הורדה
- הורד קובץ SD3 מוכן
- ייבא ל-Hy-Tek Meet Manager

---

## 🔧 ייבוא ל-Hy-Tek

1. פתח Hy-Tek Meet Manager
2. `File` → `Import` → `SDIF (.SD3)`
3. בחר את הקובץ שהורדת
4. עקוב אחר ההוראות

---

## 💻 הרצה מקומית (למפתחים)

```bash
# התקנת תלויות
pip install eel

# הרצה
python app.py
```

---

## 🏗️ בנייה ידנית

### Windows
```batch
build_windows.bat
```

### macOS
```bash
./build_mac.sh
```

---

## 📁 מבנה הפרויקט

```
sd3_converter/
├── app.py                    # אפליקציה ראשית
├── converter_core.py         # לוגיקת המרה
├── web/
│   ├── index.html           # ממשק משתמש
│   ├── style.css            # עיצוב
│   ├── script.js            # JavaScript
│   ├── background.png       # רקע
│   └── logo.png             # לוגו
├── .github/
│   └── workflows/
│       └── build-windows.yml # GitHub Actions
└── README.md
```

---

## 📄 רישיון

פותח עבור שחייני הנגב - נבחרת השחייה של שער הנגב

---

<div align="center">

**🦩 שחייני הנגב 🦩**

</div>
