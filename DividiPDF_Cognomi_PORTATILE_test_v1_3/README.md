# DividiPDF Cognomi - prototipo portatile Windows (v1.3 test)

App desktop che legge un PDF con un avviso pagoPA per pagina, riconosce il destinatario,
permette di correggere i cognomi, divide il documento e salva i PDF rinominati.
È configurata per **il modello di avviso pagaPA del Comune di Salò usato nei test**:
non è un riconoscitore universale di PDF e non esegue OCR.

## Senza password amministratore: come ottenere l'EXE tramite GitHub

1. Su GitHub crea un repository **di prova** vuoto, preferibilmente privato, in un account autorizzato.
   Non usare intestazioni/loghi istituzionali senza approvazione.
2. Carica **tutti i file e le cartelle del progetto** sul branch `main` (compresa `.github/workflows`).
   Puoi farlo da un computer di sviluppo con Git o dall'interfaccia GitHub.
3. Apri il repository > **Actions** > **Compila EXE portatile Windows** > **Run workflow**.
4. Attendi l'esito verde; apri la pagina dell'esecuzione e, in **Artifacts**, scarica
   `DividiPDF-Cognomi-Windows-portatile`.
5. Estrai lo ZIP dell'Artifact. Troverai `DividiPDF-Cognomi.exe` e `SHA256.txt`.
6. Copia l'EXE in una cartella personale scrivibile del PC di prova e avvialo con doppio clic.
   **Non devi installare Python sul PC del Comune.**

Se il sistema informatico blocca l'EXE, fermati e chiedi autorizzazione al reparto IT.
Un EXE portatile non bypassa AppLocker, WDAC, antivirus o altre policy.
Il file non è firmato digitalmente e può causare avvisi SmartScreen.
Nel workflow il binario esegue anche un test automatico `--self-test` con un PDF
sintetico, senza utilizzare dati personali.

## Pubblicare in GitHub Releases (solo dopo aver concordato l'autorizzazione)

Per chi sa usare Git, crea e invia un tag come `test-v1.3.0`: il workflow compilerà
l'EXE e creerà una **pre-release** con l'eseguibile da scaricare.
Il test manuale via Actions non pubblica automaticamente un file su Releases.

## Avvertenze

- Questa versione **non ha aggiornamenti automatici**, volutamente: si testa prima l'avvio.
- Il file va aperto da una cartella in cui l'utente ha i permessi; è comunque soggetto ai criteri IT.
- I PDF elaborati restano sul PC e **non vengono caricati su GitHub**.
- **Non aggiungere mai PDF contenenti dati dei cittadini, CSV prodotti, credenziali o chiavi nel repository.**
- Esegui un test reale su due postazioni autorizzate prima di distribuirlo ai colleghi.
- Per la distribuzione ufficiale concorda firma digitale, distribuzione e aggiornamenti con IT.
- **Licenza**: PyMuPDF è distribuito sotto AGPLv3 oppure con licenza commerciale;
  l'ente deve verificare con il proprio referente IT/legale gli obblighi della AGPL
  prima di distribuire il software. https://pymupdf.io/licensing
- In modalità `--onefile` l'eseguibile si estrae temporaneamente all'avvio, comportamento che
  alcune policy comunali potrebbero limitare; in quel caso valutare una build `--onedir`.

## Esecuzione da sorgente per sviluppatori

Su una macchina Python 3.12 con Tcl/Tk:

```console
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
```

Compilazione locale Windows: `COMPILA_SU_PC_SVILUPPO.bat` (non usarlo sui PC comunali).

## Come funziona

- Nome e cognome derivati da testo selezionabile nella stessa posizione del modello di riferimento.
- Cognomi composti riconosciuti quando non ambigui, altrimenti da correggere.
- Cognomi duplicati differenziati con il nome; ulteriore suffisso se necessario.
- Nessuna sovrascrittura dei PDF esistenti.
- Esportazione opzionale ZIP e CSV.

Codice preparato come prototipo; **la compilazione Windows e l'avvio dell'EXE non sono
ancora stati collaudati in questo ambiente**.
