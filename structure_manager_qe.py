import sys
import numpy as np

def read_template(filename="slab_template.in"):
    """
    Lê o template e armazena os átomos e suas coordenadas Z médias por camada.
    """
    layers_data = {}
    atom_lines = []
    
    with open(filename, 'r') as f:
        in_atomic_pos_block = False
        for line in f:
            if "ATOMIC_POSITIONS" in line:
                in_atomic_pos_block = True
            elif "CELL_PARAMETERS" in line or "HUBBARD" in line:
                in_atomic_pos_block = False
                
            if in_atomic_pos_block and '!' in line and 'L' in line:
                try:
                    parts = line.split('!')
                    tag = parts[-1].strip() # Pega 'L1', 'L2', etc.
                    atom_line_parts = parts[0].strip().split()
                    
                    atom_type = atom_line_parts[0]
                    x = float(atom_line_parts[1])
                    y = float(atom_line_parts[2])
                    z_initial = float(atom_line_parts[3])
                    
                    if tag not in layers_data:
                        layers_data[tag] = {'atoms': [], 'initial_z_avg': []}
                    
                    layers_data[tag]['atoms'].append({'type': atom_type, 'x': x, 'y': y})
                    layers_data[tag]['initial_z_avg'].append(z_initial)
                    atom_lines.append(line)
                except Exception as e:
                    print(f"Erro ao processar a linha: {line.strip()}")
                    print(f"Erro: {e}")
                    
    if not layers_data:
        print("Erro fatal: Nenhuma tag de camada (ex: '! L1') encontrada no bloco ATOMIC_POSITIONS.")
        sys.exit(1)

    # Calcula a posição Z média inicial de cada camada
    layer_avg_z = {}
    for tag, data in layers_data.items():
        layer_avg_z[tag] = np.mean(data['initial_z_avg'])

    # Ordena as tags pela coordenada Z média (L1=fundo, L_N=topo)
    sorted_tags = sorted(layer_avg_z.keys(), key=lambda t: layer_avg_z[t])
    
    return layers_data, sorted_tags

def write_pw_input(template_file, output_file, dist_map, layers_data, sorted_tags):
    """
    Escreve o novo arquivo de input do pw.x com as posições Z atualizadas.
    As distâncias (ex: D1-2) são a separação entre as camadas L1 e L2.
    """
    
    # 1. Calcular as novas posições Z médias para cada camada
    new_layer_z = {}
    
    # Fixa a camada mais baixa (L1) em sua posição original (ou 0.0)
    bottom_tag = sorted_tags[0]
    z_ref = np.mean(layers_data[bottom_tag]['initial_z_avg'])
    new_layer_z[bottom_tag] = z_ref
    
    # Calcula as posições das camadas acima, subindo
    for i in range(len(sorted_tags) - 1):
        tag_below = sorted_tags[i]     # ex: L1
        tag_current = sorted_tags[i+1] # ex: L2
        
        dist_tag = f"D{i+1}-{i+2}" # ex: D1-2
        
        if dist_tag not in dist_map:
            print(f"Erro: Distância {dist_tag} não fornecida no mapa. Usando Z original.")
            # Se a distância não for variada, apenas mantenha a separação original
            z_ref += (np.mean(layers_data[tag_current]['initial_z_avg']) - np.mean(layers_data[tag_below]['initial_z_avg']))
        else:
            # Se a distância for variada, use-a
            dist_to_use = dist_map[dist_tag]
            z_ref += dist_to_use
            
        new_layer_z[tag_current] = z_ref

    # 2. Escrever o novo arquivo de input
    with open(template_file, 'r') as f_in, open(output_file, 'w') as f_out:
        in_atomic_pos_block = False
        for line in f_in:
            if "ATOMIC_POSITIONS" in line:
                f_out.write(line)
                in_atomic_pos_block = True
                continue
            
            if "K_POINTS" in line: # O K_POINTS vem depois das posições no seu input
                in_atomic_pos_block = False
            
            if not in_atomic_pos_block:
                f_out.write(line)
            else:
                # Se estamos no bloco, substituímos as linhas
                if '!' in line and 'L' in line:
                    tag = line.split('!')[-1].strip()
                    atom_type = line.split()[0]
                    x = float(line.split()[1])
                    y = float(line.split()[2])
                    
                    # Pega o novo Z médio da camada
                    new_z_avg = new_layer_z[tag]
                    
                    f_out.write(f"  {atom_type}   {x:.10f}   {y:.10f}   {new_z_avg:.10f}  ! {tag}\n")
                elif line.strip(): # Copia outras linhas (como comentários) se houver
                    f_out.write(line)

# --- Lógica Principal (para ser chamada pelo bash) ---
if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("USO: python structure_manager_qe.py <template_in> <novo_in> D1-2=1.5 D2-3=1.6 ...")
        sys.exit(1)
    
    template_file = sys.argv[1]
    output_file = sys.argv[2]
    
    # Criar o mapa de distâncias (D1-2=1.5, D2-3=1.6)
    dist_map = {}
    for arg in sys.argv[3:]:
        key, value = arg.split('=')
        dist_map[key] = float(value)
        
    # Ler a estrutura base
    layers_data, sorted_tags = read_template(template_file)
    
    # Escrever o novo input do pw.x
    write_pw_input(template_file, output_file, dist_map, layers_data, sorted_tags)
    
    print(f"Arquivo '{output_file}' escrito com sucesso com as distâncias: {dist_map}")
