# SecretSanta web
1. Supabase: crea un progetto, apri SQL Editor, incolla ed esegui schema.sql una sola volta.
2. In Connect scegli Session pooler (porta 5432), copia la URI PostgreSQL e sostituisci [YOUR-PASSWORD] con la password del database (codificata URL se contiene caratteri speciali). Non pubblicarla su GitHub.
3. GitHub: crea repository e carica app.py, requirements.txt, schema.sql e README.md nella radice.
4. Render: New Web Service, collega repository, runtime Python, build command `pip install -r requirements.txt`, start command `gunicorn app:app`, piano Free se disponibile.
5. Environment: DATABASE_URL = URI Supabase; SECRET_KEY = valore casuale lungo (usa Generate se disponibile). Deploy.
6. Apri URL Render, crea gruppo, copia link. Prova con due browser separati prima di invitare gli amici. Salva i codici personali.
Il server gratuito può impiegare tempo a risvegliarsi. Non condividere credenziali. Il gestore del database può tecnicamente leggere le assegnazioni; gli utenti non possono farlo dall'app. Nessuna scadenza automatica: elimina i gruppi dal database quando non servono più. Non ancora collaudato con un database reale.
