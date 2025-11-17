#!/bin/bash
# NOME: worker_pw.sh

# --- Argumentos (D1-2 0.5 1.0 D2-3 2.0 2.6 0.01) ---
VAR1_NAME=$1
VAR1_START=$2
VAR1_FINISH=$3
VAR2_NAME=$4
VAR2_START=$5
VAR2_FINISH=$6
STEP=$7

# --- Definições ---
TEMPLATE_FILE="slab_template.in"
PYTHON_SCRIPT="structure_manager_qe.py"
OUTPUT_RFACTOR="ENERGY_MAP_FINAL.txt"
PW_EXECUTABLE="mpirun -np 10 pw.x"
# Limpa o arquivo de resultados local
rm -f $OUTPUT_RFACTOR

# --- Loop de Otimização ---
d1_val=$(echo "$VAR1_START" | bc -l)
while (( $(echo "$d1_val <= $VAR1_FINISH" | bc -l) )); do
    
    d2_val=$(echo "$VAR2_START" | bc -l)
    while (( $(echo "$d2_val <= $VAR2_FINISH" | bc -l) )); do
        
        echo "--------------------------------------------------------"
        echo "CALCULANDO: $VAR1_NAME = $d1_val | $VAR2_NAME = $d2_val"
        
        # 1. Criar o nome do arquivo de input/output
        INPUT_NAME="pw_scf.${d1_val}_${d2_val}.in"
        OUTPUT_NAME="pw_scf.${d1_val}_${d2_val}.out"
        
        # 2. Construir o arquivo de input do pw.x
        python3 $PYTHON_SCRIPT $TEMPLATE_FILE $INPUT_NAME \
                "$VAR1_NAME=$d1_val" \
                "$VAR2_NAME=$d2_val"
                # (Adicione mais distâncias fixas aqui se precisar, ex: "D3-4=1.8")
        
        # 3. Executar o pw.x
        $PW_EXECUTABLE -in $INPUT_NAME > $OUTPUT_NAME
        
        # 4. Extrair a Energia Total
        ENERGY=$(grep "!    total energy" $OUTPUT_NAME | tail -1 | awk '{print $5}')
        
        # 5. Salvar o resultado (D1-2, D2-3, Energia)
        if [ -n "$ENERGY" ]; then
            echo "$d1_val $d2_val $ENERGY" >> $OUTPUT_RFACTOR
        else
            echo "⚠️  CÁLCULO FALHOU PARA $d1_val $d2_val"
            echo "$d1_val $d2_val NaN" >> $OUTPUT_RFACTOR
        fi
        
        # Limpa os arquivos pesados (opcional, mas recomendado)
        rm -rf ./output_slab/
        rm -f $INPUT_NAME $OUTPUT_NAME
        
        d2_val=$(echo "scale=8; $d2_val + $STEP" | bc -l)
    done
    d1_val=$(echo "scale=8; $d1_val + $STEP" | bc -l)
done

echo "✅ Bloco de Otimização concluído."
