# Синхронізація між пристроями (один раз, ~5 хв, безкоштовно)

1. Відкрийте https://console.firebase.google.com → «Add project» (Google Analytics можна вимкнути).
2. Build → Authentication → Get started → Sign-in method → Email/Password → увімкнути → Save.
3. Build → Firestore Database → Create database → оберіть регіон (напр. eur3) → Start in production mode.
4. Firestore → вкладка Rules → замініть вміст на це і натисніть Publish:

   rules_version = '2';
   service cloud.firestore {
     match /databases/{database}/documents {
       match /users/{uid} {
         allow read, write: if request.auth != null && request.auth.uid == uid;
       }
     }
   }

5. Project settings (⚙) → General → Your apps → «</>» (Web) → зареєструйте застосунок → скопіюйте apiKey та projectId.
6. У застосунку: ☁ Синхронізація → вставте apiKey, projectId, пошту й пароль → «Створити акаунт».
7. На іншому пристрої: ☁ Синхронізація → (за бажання вставте «код налаштування», який дає кнопка на першому) → пошта й пароль → «Увійти».

Порада: впишіть apiKey і projectId у рядок DEFAULT_CFG на початку скрипта в index.html до завантаження на хостинг —
тоді на всіх пристроях потрібно вводити лише пошту й пароль.
