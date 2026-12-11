# InstaUnfollow

Gestor de seguidos con Tkinter + Playwright. Se conecta a **tu Chrome real** (sesión ya iniciada).

## Uso
```bash
pip install -r requirements.txt
python main.py
```
1. «Abrir Chrome» (primera vez: inicia sesión en Instagram) → «Actualizar».
2. «Analizar cuenta» → revisa la pestaña **Candidatos**, desmarca o protege cuentas.
3. «Dejar de seguir (N)» → confirma. Todo queda en `~/.instaunfollow/data/history.csv`.

No hace falta `playwright install`: se usa tu Chrome instalado.

## Estructura
```
main.py                      entrada
instaunfollow/
  app.py                     arranque (config + logging + ventana)
  config/settings.py         puerto, perfil, pausas, límite por ejecución
  core/                      lógica sin Tk ni navegador (testeable)
    analyzer.py parsing.py models.py events.py tasks.py
  infra/                     todo lo que toca Instagram/Chrome
    browser.py instagram.py selectors.py   <- si IG cambia, edita selectors.py
  storage/                   whitelist.json y history.csv
  ui/                        ventana y paneles
tests/                       pytest
```
Regla de dependencias: `ui → core → infra/storage`. El hilo de trabajo nunca toca Tk:
publica eventos en una `queue.Queue` y la UI los consume cada 100 ms.

## Configuración
`~/.instaunfollow/settings.json` (opcional), p. ej.:
```json
{"chrome_profile_dir": "C:\\chrome-debug", "max_unfollows_per_run": 50, "delay_min": 8, "delay_max": 15}
```
