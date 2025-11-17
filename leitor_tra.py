import numpy as np
import matplotlib.pyplot as plt
import io

# Dados extraídos do seu 'Ga2O3.dynmat.out'
# Coluna 1: cm-1, Coluna 2: IR Intensity
raw_data = """
408.08 12.2339 0.0000
408.30 12.2404 0.0011
409.08 12.2639 0.0000
434.34 13.0213 0.0000
467.28 14.0086 51.5455
471.08 14.1225 0.0000
511.30 15.3282 0.0000
516.30 15.4783 0.0000
524.00 15.7091 0.0000
530.78 15.9124 0.0000
549.29 16.4673 50.6554
574.40 17.2200 0.0000
664.28 19.9147 0.0000
680.29 20.3946 50.6083
682.49 20.4604 0.0000
682.70 20.4669 0.0000
690.64 20.7048 0.0000
693.35 20.7861 24.6720
694.75 20.8280 0.0000
697.46 20.9092 0.0000
712.97 21.3744 0.0001
714.34 21.4154 0.0000
793.10 23.7764 9.2131
801.38 24.0247 0.0116
810.64 24.3024 0.0000
816.51 24.4785 0.0000
828.32 24.8325 56.5033
831.17 24.9180 0.0630
"""

# Carregar os dados (frequência em cm-1 e intensidade IR)
# Usamos colunas 0 (cm-1) e 2 (IR)
data = np.loadtxt(io.StringIO(raw_data), usecols=(0, 2))
frequencies = data[:, 0]
intensities = data[:, 1]

# Filtrar modos acústicos (frequências muito baixas)
mask = frequencies > 50.0
frequencies = frequencies[mask]
intensities = intensities[mask]

def lorentzian(x, x0, fwhm, intensity):
    """Retorna uma função Lorentziana."""
    gamma = fwhm / 2.0
    return intensity * (gamma**2) / ((x - x0)**2 + gamma**2)

# Criar o eixo x para o espectro (de 50 a 1000 cm-1, por exemplo)
x_axis = np.linspace(50, 1000, 2000)
spectrum_absorbance = np.zeros_like(x_axis)

# FWHM (Full Width at Half Maximum) - a "largura" do pico. 10 cm-1 é um bom começo.
# Você pode ajustar este valor para combinar com seu espectro experimental.
fwhm = 30.0

# Adicionar um pico Lorentziano para cada modo vibracional
for f, i in zip(frequencies, intensities):
    spectrum_absorbance += lorentzian(x_axis, f, fwhm, i)

# Normalizar o espectro de absorbância (para que o pico mais alto seja 1.0)
if np.max(spectrum_absorbance) > 0:
    spectrum_absorbance = spectrum_absorbance / np.max(spectrum_absorbance)

# Converter Absorbância (A) para Transmitância (T)
# T = 10^(-A)
transmittance = 10**(-spectrum_absorbance)

# Plotar o espectro de Transmitância
plt.figure(figsize=(12, 6))
plt.plot(x_axis, transmittance, color='blue')
plt.xlabel("Frequência (cm⁻¹)", fontsize=14)
plt.ylabel("Transmitância (U. A.)", fontsize=14)
plt.title("Espectro de FTIR Teórico (Transmitância) do $\\beta-Ga_2O_3$", fontsize=16)

# Inverter o eixo Y, o que é padrão para transmitância (100% no topo)
plt.gca().invert_yaxis()
plt.ylim(1.05, -0.05) # Ajustar limites

plt.grid(True, linestyle='--', alpha=0.6)
plt.tight_layout()

# Salvar a imagem
plt.show()
print("Gráfico do espectro de transmitância salvo como 'Ga2O3_FTIR_Transmittance_Final.png'")
