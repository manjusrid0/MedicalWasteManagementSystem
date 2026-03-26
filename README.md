# 🏥 Smart Medical Waste Management System

A **Flask-based intelligent waste management platform** designed to improve how hospitals handle biomedical waste using **real-time tracking, automation, and AI insights**.

---

## 🚀 Overview

Traditional waste management systems are **manual, reactive, and error-prone**.

This project transforms the process into a **smart, automated, and data-driven system** that ensures:

* Better **safety**
* Faster **decision-making**
* Improved **compliance**

---

## ✨ Key Features

### 🔷 Staff Module

* Add waste with **auto bin color assignment**
* Automatic **risk calculation & task creation**
* Update waste status (**Generated → Disposed**)
* View **assigned tasks with priority & deadlines**
* Real-time **alerts for critical waste**
* Complaint system with **image upload & tracking**
* Smart assistant for **instant queries**

---

### 🔶 Admin Module

* Central **dashboard overview**
* **Live command center** (real-time monitoring)
* Waste **analytics & insights**
* AI-based **trend analysis & predictions**
* **Route optimization** for waste collection
* Complaint management system
* Bin & inventory tracking
* Multi-hospital monitoring
* Export reports (**CSV for audits/compliance**)

---

## 🧠 Tech Stack

* **Backend:** Flask (Python)
* **Frontend:** HTML, Tailwind CSS, JavaScript
* **Database:** SQLite
* **AI Logic:** Custom Python services (risk analysis, trends)
* **Deployment:** Render (Gunicorn server)

---

## 📂 Project Structure

```
project/
│── app.py
│── services.py
│── requirements.txt
│── Procfile
│── templates/
│── static/
```

---

## ⚙️ Installation & Setup

### 1️⃣ Clone the repository

```
git clone https://github.com/manjusrid0/MesicalWasteManagementSystem.git
cd YOUR_REPO
```

### 2️⃣ Create virtual environment

```
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows
```

### 3️⃣ Install dependencies

```
pip install -r requirements.txt
```

### 4️⃣ Run the application

```
python app.py
```

App will run at:

```
http://127.0.0.1:5000/
```

---

## 🌐 Deployment

This project is deployed using **Render**.

### Steps:

* Push code to GitHub
* Connect repo to Render
* Add:

  * Build command: `pip install -r requirements.txt`
  * Start command: `gunicorn app:app`

---

## 📊 Use Cases

* Hospitals & Clinics
* Biomedical Waste Monitoring
* Smart City Waste Systems
* Multi-location Healthcare Chains

---

## 🔐 Future Enhancements

* IoT-based smart bins
* Advanced AI predictions
* Mobile app integration
* Role-based access control
* Cloud database (PostgreSQL)

---

## 🤝 Contribution

Contributions are welcome.
Feel free to fork, improve, and submit pull requests.

---

## 📄 License

This project is for educational and research purposes.

---

## 💡 Final Note

> “We don’t just collect waste data — we turn it into actionable intelligence.”

---

## 🔗 Live Demo

👉 https://medicalwastemanagementsystem.onrender.com
