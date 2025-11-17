#!/bin/bash
# NOME: master_pw.sh
# (Adaptado da lógica do master_satleed.sh)

# --- VALIDAÇÃO DOS ARGUMENTOS ---
if [ "$#" -ne 8 ]; then
    echo "USO: $0 <VAR1_NOME> <INÍCIO1> <FIM1> <VAR2_NOME> <INÍCIO2> <FIM2> <PASSO> <N_DIVISOES>"
    echo "EXEMPLO: $0 D1-2 1.0 1.5 D2-3 1.5 2.0 0.05 4"
    exit 1
fi

export LC_NUMERIC=C

# --- PARÂMETROS GLOBAIS ---
VAR1_NAME=$1
VAR1_START_TOTAL=$2
VAR1_FINISH_TOTAL=$3
VAR2_NAME=$4
VAR2_START_TOTAL=$5
VAR2_FINISH_TOTAL=$6
STEP=$7
DIVISOES=$8

# --- BLOCO DE LIMPEZA ---
echo "🧹 LIMPANDO DIRETÓRIOS DE EXECUÇÕES ANTERIORES (run_*)..."
rm -rf run_*
echo "🧼 LIMPEZA CONCLUÍDA."

echo "================================================="
echo "ORQUESTRADOR DE MAPEAMENTO DE ENERGIA PW.X INICIADO"
echo "Variável 1 (X): $VAR1_NAME de $VAR1_START_TOTAL a $VAR1_FINISH_TOTAL"
echo "Variável 2 (Y): $VAR2_NAME de $VAR2_START_TOTAL a $VAR2_FINISH_TOTAL"
echo "Passo: $STEP"
echo "Jobs Paralelos: $DIVISOES"
echo "-------------------------------------------------"

# ==============================================================================
# === LÓGICA DE DIVISÃO DE TAREFAS (Baseada no seu script mestre) ===
# ==============================================================================
echo "🔢 GERANDO LISTA COMPLETA DE PONTOS PARA A VARIÁVEL 1..."
ALL_VALUES=$(seq $VAR1_START_TOTAL $STEP $VAR1_FINISH_TOTAL)
NUM_VALUES=$(echo "$ALL_VALUES" | wc -l)
echo "   -> TOTAL DE $NUM_VALUES PONTOS A SEREM CALCULADOS."

# CALCULA QUANTOS PONTOS CADA JOB IRÁ PROCESSAR
VALS_PER_JOB=$((NUM_VALUES / DIVISOES))
REMAINDER=$((NUM_VALUES % DIVISOES))
echo "   -> DIVIDINDO EM $DIVISOES JOBS PARALELOS."
echo "   -> CADA JOB TERÁ APROXIMADAMENTE $VALS_PER_JOB PONTOS."

CURRENT_LINE=1
for i in $(seq 1 $DIVISOES)
do
    CHUNK_SIZE=$VALS_PER_JOB
    if [ $i -le $REMAINDER ]; then
        CHUNK_SIZE=$((VALS_PER_JOB + 1))
    fi

    if [ $CHUNK_SIZE -eq 0 ]; then
        continue
    fi
    
    END_LINE=$((CURRENT_LINE + CHUNK_SIZE - 1))

    # Extrai o valor inicial e final para este job
    START_VAL=$(echo "$ALL_VALUES" | sed -n "${CURRENT_LINE}p")
    END_VAL=$(echo "$ALL_VALUES" | sed -n "${END_LINE}p")

    echo "=> PREPARANDO JOB $i: $VAR1_NAME DE $START_VAL A $END_VAL"

    DIR_JOB="run_${i}"
    mkdir -p $DIR_JOB

    echo "   COPIANDO ARQUIVOS PARA A PASTA $DIR_JOB..."
    # Copia os scripts, o template e os pseudopotenciais
    cp worker_pw.sh $DIR_JOB/
    cp structure_manager_qe.py $DIR_JOB/
    cp slab_template.in $DIR_JOB/
    cp -r pseudos/ $DIR_JOB/

    (
      cd $DIR_JOB
      echo "   LANÇANDO JOB $i EM BACKGROUND (PID: $$)..."
      # Lança o worker_pw.sh com os argumentos corretos
      ./worker_pw.sh "$VAR1_NAME" "$START_VAL" "$END_VAL" \
                     "$VAR2_NAME" "$VAR2_START_TOTAL" "$VAR2_FINISH_TOTAL" \
                     "$STEP"
    ) &

    CURRENT_LINE=$((END_LINE + 1))
done
# ==============================================================================

# --- AGUARDAR E FINALIZAR ---
echo "-------------------------------------------------"
echo "TODOS OS $DIVISOES JOBS FORAM LANÇADOS."
echo "AGUARDANDO A FINALIZAÇÃO DE TODOS..."
wait

echo "================================================="
echo "TODOS OS JOBS TERMINARAM!"
echo "================================================="

# --- CONSOLIDAÇÃO DOS RESULTADOS ---
ARQUIVO_FINAL="MAPA_DE_ENERGIA_CONSOLIDADO.txt"
echo "CONSOLIDANDO RESULTADOS NO ARQUIVO: $ARQUIVO_FINAL"
rm -f $ARQUIVO_FINAL
cat run_*/ENERGY_MAP_FINAL.txt >> $ARQUIVO_FINAL 2>/dev/null

echo "PROCESSO CONCLUÍDO COM SUCESSO!"
echo "Use 'cat $ARQUIVO_FINAL' para ver os resultados D12, D23, Energia."
