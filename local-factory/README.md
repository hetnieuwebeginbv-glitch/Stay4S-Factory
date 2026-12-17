# Stay4S Factory lokaal

Start vanuit deze map met Python 3.11+ en SQLite 3.35+.

```sh
python3 -m unittest -v
python3 factory.py
```

Open http://127.0.0.1:4788 en stop met Ctrl+C. Geen pip of Docker nodig.

Kies Spectre en plak bijvoorbeeld

```
INFO service gestart
WARN wachtrij loopt op
ERROR verwerking mislukt
```

Klik op Opdracht starten. Open de kaart en download het rapport. Verwacht treffers op regels 2 en 3. De woordfilter kan meldingen missen of verkeerd interpreteren.

Voor schrijven en analyseren moet Ollama lokaal actief zijn met een geïnstalleerd lokaal model. Controleer met ollama list. De standaard is huihui_ai/qwen3-abliterated:4b. Een andere lokale modelnaam kun je bij starten instellen met FACTORY_MODEL. Gebruik geen cloudmodel voor privégegevens. Elke taak onthoudt het gekozen model. Dien de taak opnieuw in om van model te wisselen.

Eén worker verwerkt de wachtrij op volgorde en herneemt onderbroken taken vanaf het begin. Na een ongeldig AI-antwoord volgt één herstelpoging. Concept betekent dat de drie tekstvelden aanwezig zijn. Controleer de feiten zelf. De modellen krijgen geen shell of gereedschappen.

Voor één gebruiker op een vertrouwde computer. De laatste 100 taken zijn zichtbaar. Alle invoer en resultaten blijven onversleuteld in tasks.sqlite3 totdat je ze zelf verwijdert. Deel de database niet. Er is geen login. Stel de server niet open op je netwerk.

Deze zelfstandige versie gebruikt geen WhatsApp, Redis, live Spectre-koppeling of trainingsdiensten.
