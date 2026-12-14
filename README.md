# SADA LatAm — Scout das ligas latino-americanas

App de scouting do SADA (Sistema de Análise de Dados de Atletas) para as competições da
América Latina. Usa **a mesma estrutura do SADA Brasil** (`waltfilipe/sada-test`): ratings
por posição, perfis, ficha do atleta, comparar, panorama, similares entre ligas, PDF,
heatmaps SofaScore, fotos e vínculo com o Transfermarkt. Muda só o catálogo de competições
e a capa, que tem um mapa da América Latina por país.

O repositório do Brasil não é alterado: este é um app separado, com deploy próprio na Vercel.

## Competições

| País | Liga | id no site | Temporada |
|---|---|---|---|
| Argentina | Liga Profesional (Primera División) | `arg-primera` | 2026 |

Liga nova = 3 passos:

1. `lib/latamHub.ts`: id em `LATAM_LEAGUE_IDS` e entrada no país (`members`). Um país
   novo também entra em `LATAM_COUNTRIES`, com `nationality` em inglês, como vem do Wyscout.
2. `scripts/latam/competitions.json`: ids SofaScore (`unique_tournament_id`, URL da liga)
   e códigos Transfermarkt.
3. `lib/matchGrades.ts` (`LEAGUE_TM_COMPS`): códigos TM do match log.

O mapa (`lib/latamMap.ts`) é gerado por `scripts/build_latam_map.py` a partir do Natural Earth.

## Dados de uma liga

```
wyscout/2026/arg-primera-pt1.xlsx      exportação Wyscout (+ pt2, pt3… se passar de 500 linhas)
sofascore/arg-primera/2026/defensive.csv   stats defensivas por jogo (SofaScore)
sofascore/arg-primera/2026/heatmaps/       heatmap da temporada por atleta ({ss_id}.json)
data/arg-primera/                          saída do build (players, family-*, profiles, meta)
photos/                                    fotos SofaScore (manifest.json)
```

**Wyscout:** exporte com o **mesmo preset de colunas do SADA Brasil**, em português ou
inglês. O motor traduz o inglês pela ordem das colunas (`reference/wyscout-columns-pt.json`);
se o número de colunas não bater, o build para e avisa.

## Coleta + build (na sua máquina)

O SofaScore bloqueia acessos de datacenter (Akamai/403), então a coleta usa o seu Chrome
via CDP, como no SADA Brasil:

```bash
pip install -r requirements.txt tacoscore playwright
npm install
```

```bash
chrome --remote-debugging-port=9222 --user-data-dir=/tmp/sada-cdp
```

```bash
python -u scripts/latam/collect_league.py --league arg-primera
```

O script resolve as temporadas 2026 da liga no SofaScore (Apertura + Clausura) e roda, em
ordem: stats defensivas → heatmaps → build (Wyscout + SofaScore + Transfermarkt) → carimbo
do id SofaScore → fotos → mapas de calor pelo id carimbado → identidade (`athlete_id`). Tudo é retomável (`--resume`), e cada etapa pode
ser pulada com `--skip-<etapa>`. Para um teste rápido, use `--limit 5`.

Só o build (com os arquivos já no lugar):

```bash
python scripts/build_site_data.py --league arg-primera
```

## Rodar o site

```bash
npm run dev        # desenvolvimento
npm run build      # build de produção (Vercel)
npx tsc --noEmit   # typecheck
```

## Publicar no Vercel

O Vercel publica o branch padrão do repositório (`claude/vibrant-turing-wre3l1`);
o `main` é uma cópia sincronizada dele.

1. vercel.com → **Add New… → Project** → importe `waltfilipe/sada-latinoamerica`.
2. Framework: **Next.js** (detectado; `vercel.json` já fixa). Build: `npm run build`.
   Nenhuma variável de ambiente é obrigatória.
3. Em **Settings → Git**, a Production Branch é o branch padrão (`claude/vibrant-turing-wre3l1`).
4. Cada push nele publica; outros branches viram preview.

Os dados vão no próprio repositório (`data/`, `photos/`), sem banco externo.

## Diferenças em relação ao SADA Brasil

- **Valor SADA desligado** (`SADA_VALUE_ENABLED` em `lib/valorSada.server.ts`): o modelo
  v4/v5 foi calibrado no mercado brasileiro (G12, Séries A–D). A ficha mostra só o valor
  Transfermarkt até o modelo ser recalibrado.
- **Filtro de origem**: "Nacionais × Estrangeiros" relativo ao país da liga.
- **Mapa de ações / xPass / GPS**: dependem de coletas extras (coordenadas de passe, Run).
  Ficam desligados até a coleta da liga (`ACTION_MAP_SEASONS` em `lib/actionMap.ts`).
- **Elencos / time sombra**: continuam no app SADA-Elencos compartilhado.
- **Identidade**: sem o grafo das Séries A/B/C, `scripts/latam/build_latam_people.py`
  substitui os passos 1–2 da cadeia (pessoas pelo id SofaScore carimbado, depois tm_id;
  nascimento ±1; duplicata do Wyscout no mesmo clube junta). Depois:
  `build_athlete_registry.py` → `apply_athlete_ids.py`. Os `athlete_id` são estáveis
  entre execuções (registro em `data/cross-season/athletes.json`).
- **Mapas de calor**: `scripts/latam/apply_heatmaps_by_ss.py` casa o mapa só pelo id
  SofaScore carimbado (o import do build casa por nome e erra homônimos como "L. Paredes").
- **Transfermarkt**: casamento exige uma palavra do nome em comum — só a inicial
  ("B." × "Brian") não basta, mesmo com clube + nascimento batendo.
- **Tamanho no Vercel**: as funções levam as `family-*.json` de todas as ligas
  (~75 MB por liga; 2 ligas ≈ 153 MB de 250 MB). Antes da 3ª–4ª liga, mover os dados para
  um storage (Blob) ou dividir por liga.
- As notas técnicas do motor (cadeia de identidade, heatmap, PDF etc.) estão em `AGENTS.md`
  e valem igual. As partes de estaduais e Séries A–D são histórico do SADA Brasil.
