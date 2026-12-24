# StrTracker — instruções para o Claude

StrTracker é um PWA de acompanhamento de **sobrecarga progressiva** na academia. O objetivo é ser o melhor app desse tipo.
Ele está publicado no GitHub Pages: https://mannysouzabr.github.io/StrTracker/ (o deploy sai da branch `main`).
Fala com o dono em **português**. O código e os comentários podem ficar em PT. Os eventos de analytics são sempre em inglês.

## Regras que valem para toda mudança
1. **Interface bilíngue, sempre.** Todo texto visível passa por `t(key, vars)`. Cada linha da tabela `STR` é `[en, pt]`.
   - Nunca escreva texto solto no HTML ou no JS.
   - Para plural use `tn(key, n, vars)`; ela busca a variante `key_1` quando existir.
   - Datas e números formatados via `fmtDate`, `fmtKg` e `fmtNum`, que seguem o idioma.
   - Rode `python3 tests/i18n_check.py`: precisa dar `bad rows []`.
2. **Avaliadores falam inglês.** O onboarding começa pelo seletor de idioma, então não mexa nessa ordem.
3. **Sem build.** O app inteiro é um único `index.html` em JS puro, mais `sw.js`, `manifest.webmanifest`, `icons/` e `data/`.
   - Não introduza bundler, framework ou dependências de runtime.
4. **Os dados do usuário são sagrados.**
   - Ficam no `localStorage`, chave `liftmap:v1`. O nome antigo é proposital e não deve mudar.
   - `S.version` fica **1**: clientes antigos rejeitam outras versões e sobrescreveriam os dados.
   - Mudanças de esquema sobem `S.schema` (hoje **2**). Elas precisam de migração idempotente em `migrate()`, que roda no load, no restore do Drive e no import.
   - IDs de exercício da biblioteca (`db_*` e `fe_*`) **nunca** mudam nem somem, porque o histórico aponta para eles.
   - Os nomes em inglês da biblioteca também não mudam.
5. **Toda versão nova** sobe `APP_VERSION` no `index.html` **e** `CACHE` no `sw.js`. Sem isso, os celulares ficam presos na versão antiga.
6. **Revisão antes de publicar.** Use um agente revisor independente (Opus, esforço alto). Ele lê o diff, roda os testes e tenta quebrar os fluxos novos antes de cada release. Corrija o que ele achar.
7. Commit e push só quando o dono pedir. Push na `main` publica o site.

## Arquitetura (index.html)
- **Estado:** `S = { version:1, schema:2, user, exercises, workouts, sessions, cardio, settings }`.
  - `save()` grava e incrementa `dataRev`; `historyFor()` é memoizado em cima dele.
  - O rascunho do treino em andamento fica em `liftmap:draft`; o timer de descanso em `liftmap:rest`.
- **Sessão (v3).** Cada entrada tem a forma `{exerciseId, log:[{load, reps, rir?}], target?:{lo,hi}}`.
  - Os campos `load/sets/reps` são um espelho legado (`syncLegacy`/`legacyOf`), mantido para clientes antigos.
  - Opcionais da v3.2 (sem subir `schema`; ausente = não registrado): `log[].rest` (segundos desde o ✓ anterior), `note` (nota do exercício) e `warmup:[{load,reps}]`.
    O aquecimento fica **fora** do `log` de propósito: nada de volume, progressão ou recorde o enxerga. `migrateEntry` preserva e higieniza os três.
  - Esforço do treino (v3.3): `session.effort` 1–5 (☁️ leve e fofo → 🥵 esforço máximo, tabela `EFFORT`), opcional e editável depois.
    É a base dos relatórios/insights mensais: junto com `startedAt`/`finishedAt` (duração real) e `date`. `migrate()` descarta valores fora de 1–5.
- **Cardio (v3.4):** `{id, date, type, minutes, km|null, intensity, notes, effort?, floors?|steps?}`.
  - `effort` 1–5 usa a mesma escala `EFFORT` da força. `intensity` (light/moderate/hard) virou espelho legado gravado a partir do esforço (`intensityOf`).
    Registros antigos sem `effort` são exibidos via `cardioEffort()` (light→2, moderate→3, hard→4) **sem reescrever o dado**.
  - Escada (`type:'stairs'`) mede `floors` **ou** `steps` (inteiros) em vez de km; a unidade preferida fica em `settings.stairUnit`. `migrate()` higieniza os três campos.
  - O calendário e o resumo de esforço do mês contam força **e** cardio.
- **Relatório mensal (v3.4, rota `#relatorio`, `viewRelatorio`):** aberto pelo botão no calendário (`open-report`). Calculado na hora, nada é gravado.
  - `periodStats(from,to)`/`monthStats(ym, upto)`/`monthWeeks`/`liftProgress`/`prsBetween`.
  - Seções: destaques, KPIs com delta mês contra mês (mês em andamento compara com os mesmos N dias do anterior), semanas do mês, 1RM estimado primeira→última vez no mês, últimos 6 meses, referências (média dos 3 meses anteriores, melhor mês, OMS: ≥2 dias de força e ≥150 min aeróbicos/semana com intensos valendo 2, músculos na `WEEK_TARGET`).
  - Evento `monthly_report_viewed` (uma vez por mês exibido).
- **Progressão:**
  - `progress(hist, ex, item, refDate)` é uma função pura. Ela faz dupla progressão dentro da faixa de reps e leva em conta o RIR (alvo 2).
  - Os incrementos dependem do equipamento (`baseIncrement`), com um passo aprendido do histórico (`incrementFor`).
  - Tipos de sugestão: `up`, `up_big`, `up_easy`, `same`, `complete_sets`, `repeat_miss`, `drop`, `gap`, `estimate`, `first`, `reps`, `reps_top`.
  - O wrapper é `suggestFor()`.
  - O self-test fica na rota `#selftest` (`runSelfTest()`).
- **Fluxo de treino (v3.3):** tudo começa em "Iniciar treino" (`openStartSheet`): primeiro **recorrente** (treinos salvos) ou **avulso** (vazio, músculos pendentes, repetir). O "+ Treino de força" do calendário entra pela mesma folha, com a data.
  - O treino em andamento fica salvo em `liftmap:draft` desde a abertura (mesmo vazio) e roda com cronômetro até **Concluir** ou **Descartar**. Fechar (✕/Esc/fora) só **minimiza**: a barra `#sessionBar` mostra o tempo e retoma.
  - Ao concluir, o app pede o esforço (pode pular). O calendário de Consistência mostra o emoji do dia e o resumo do mês.
- **Modal de treino** (`openSession`/`openSessionInner`):
  - Placeholders mostram a sugestão; um campo vazio vale o placeholder.
  - A carga digitada é copiada para as séries de baixo.
  - Cada série tem ✓ e faixa de RIR, mais botões ±série.
  - Há um painel para séries não marcadas.
  - O rascunho é persistido com debounce.
  - `modalCloseGuard` minimiza o treino em andamento (nunca descarta sem o botão Descartar).
  - Ao abrir um treino novo com rascunho existente, o app pergunta se retoma ou descarta.
- **Ferramentas (v3.2):**
  - Folha "Iniciar treino" (`openStartSheet`): treinos salvos com o "Próximo" da rotação (`nextWorkoutId`), treino livre, músculos pendentes e repetir sessão avulsa.
  - Músculos pendentes (v3.5: **janela móvel de 7 dias**, `PENDING_DAYS`/`gapFrom()`, não zera na segunda): `WEEK_TARGET` (séries mínimas em 7 dias) → `weekVolume`/`muscleGaps`; cada músculo mostra o último treino (`muscleLast`/`agoText`); `gapOptions` dá 3 opções (conhecido recente, conhecido esquecido, novo da biblioteca).
    Dentro do treino, o seletor abre em `mode:'gaps'`.
  - Timer de descanso global (`restStart`/`restRender`, pílula `#restPill`): inicia ao marcar ✓ (desligável em "Timer automático"); ±15 s fica salvo por exercício em `settings.restByEx`.
  - Descanso padrão (v3.5): `settings.restSec` = `'auto'` (pela faixa de reps, comportamento antigo) ou um de `REST_OPTS` (60–240 s). Escolhido no onboarding (passo do nome) e em **Ajustes** (`openSettings`, botão ⚙ `#setBtn` no cabeçalho: idioma, descanso, timer automático, som, meta semanal). `restByEx` continua vencendo; "Usar o padrão" o limpa. Evento `rest_default_changed`.
  - Aquecimento (`warmupSets`), calculadora de anilhas (`platesFor`, barra por equipamento em `settings.bars`) e nota por exercício.
- **Biblioteca de exercícios** (`data/exercises.json`):
  - Formato: `{equipment:{key:[en,pt]}, exercises:[{id, n:[en,pt], p, s, q, a?, c?, h?, r?}]}`.
  - `a` = apelidos, `c` = stretch/plyo, `h` = oculto (duplicata, mantido só por causa de IDs antigos), `r` = exercício "principal" (desempate na busca).
  - Carrega sob demanda: `loadLibrary()` busca `?v=APP_VERSION`.
  - `refreshLibraryNames()` atualiza os nomes salvos de exercícios da biblioteca.
- **Busca:** `fold()` + `queryTokens()` + `matchScore()`, sem acento e por prefixo de palavra, com níveis nome → apelido → equipamento.
  - Desempate: principal → equipamento comum → nome curto.
- **Seletor de exercício** (`openPicker`, camada `#layer2` sobre o modal):
  - Fluxo: região → exercício, com busca.
  - "+ Criar …" abre o formulário de exercício personalizado (`renderPickerCreate`/`pickerCreateSave`). Nele o equipamento é obrigatório.
- **Backup:** Google Drive via GIS token client, escopo `drive.file`. Também dá para exportar e importar arquivo.
- **Analytics:** PostHog (o `phc_` público já está no HTML, em `window.STRTRACKER_POSTHOG`). Não há botão do PostHog na interface; o painel de eventos abre em `#debug`.
  - Todo evento passa por `track()`, com nomes `object_verb` em snake_case e inglês.
  - `identify` só acontece quando o usuário tem nome.
  - Propriedades de pessoa saem via `syncPersonProps()`.
  - Ao criar evento ou propriedade, siga o padrão e inclua payloads úteis para HogQL.
- O client_id do Google também é público e está no HTML (`window.STRTRACKER_GOOGLE`).

## Testes
- Instalar: `pip install playwright`. Use o Chrome em `/usr/bin/google-chrome` ou a variável `CHROME=…`; senão, rode `playwright install chromium`.
- Rodar tudo: `tests/run_all.sh`.
- Suítes:
  - `t10`: self-test de progressão e migração.
  - `t11`: registro série a série, rascunho e paridade de migração com a v2.2 (`tests/fixtures/index_v22.html`).
  - `t12`: busca e criação de exercício.
  - `t13`: toque duplo e exercícios de peso corporal.
  - `t16`: janela móvel dos músculos pendentes (relógio numa segunda), descanso padrão no onboarding e nos Ajustes.
  - `t15`: esforço no cardio, escada em andares/degraus e relatório mensal.
  - `t14`: iniciar treino (recorrente/avulso), sessão minimizada com cronômetro, esforço e calendário, músculos pendentes, timer (relógio simulado), aquecimento, anilhas e notas.
  - `t6`: bilíngue, Drive simulado e offline.
  - `t9`: seletor, repetir treino, consistência e cardio.
  - `t7`: chamadas de pessoa no PostHog.
  - `i18n_check`: chaves e linhas da tabela `STR`.
- Screenshots e cópias do site vão para `tests/out/` (ignorado pelo git). **Olhe as screenshots em 390px** depois de mudar a interface.

## Biblioteca de exercícios (tools/library)
- Para regerar: `tools/library/fetch_sources.sh && python3 tools/library/build.py`. Isso escreve `data/exercises.json` e `report.json`.
- Fontes:
  - Base v3.0 (`base_exercises_v30.json`, do hasaneyldrm/exercises-dataset, MIT).
  - yuhonas/free-exercise-db (Unlicense).
  - gugeldev/exercicios-bd-ptbr (CC0, nomes PT-BR).
  - exercemus (apelidos).
  - Créditos em `data/EXERCISES-DATA-LICENSE.txt` e na string `lib_credit`.
- Regras do build (não afrouxar sem motivo):
  - A deduplicação é estrita e um para um.
  - Só renomeia em PT um exercício `db_*` se o nome antigo tinha inglês **e** o novo passa em `ptbr_ok`.
  - Colisões entre duas entradas da base viram `h:1`.
  - Os apelidos de gíria (`SLANG`) têm guarda por região (`GUARD`/`NOT_FOR`).
- Pendências conhecidas: cerca de 300 nomes PT antigos ainda têm palavras em inglês (variações raras). Não há mídia (fotos e vídeos).

## Roadmap (ideias combinadas, ainda não feitas)
percentil/benchmark da comunidade no relatório (depende das contas), kg/lb, superséries, metas editáveis por músculo, RIR alvo por exercício do treino, alternar RPE/RIR, menu por série (copiar/apagar), detecção de platô, programas/periodização, sincronização na nuvem, fotos dos exercícios.
