Sons de teclado mecânico para Linux, Windows e macOS.

### Novidades da versão 1.3.1
- **Economia real de bateria no Linux (PipeWire):** desativa o cliente JACK fantasma do PortAudio (`PIPEWIRE_NOJACK=1`), eliminando ~200+ acordadas/segundo da CPU enquanto o notebook está parado, além de reduzir threads ociosas do OpenBLAS.
- **Mais segurança e estabilidade:** serviço systemd no Linux restrito a sockets Unix (`RestrictAddressFamilies=AF_UNIX` + `NoNewPrivileges=yes`), timeout no socket de controle do daemon para nunca travar com clientes parados e teto de versão nas dependências.

### Destaques da série 1.3
- **6 novos pacotes de som (17 no total):** Creamy Thock, Silent Night, Marimba Zen, Raindrop, Bubble Pop e Retro 8-bit.
- **Interface renovada (Linux GTK4 e Windows/macOS Qt):** layout compacto, filtros por categoria, busca rápida, badges coloridos e descrições em português.
- **Mais controle de áudio:** ajuste de **tom do som** (de mais grave/thock a mais agudo), toggle de **som ao soltar a tecla** e mini teclas `T H O N K Y ␣ ↵` interativas no campo de teste.

### Qual arquivo baixar

| Sistema | Arquivo |
|---|---|
| Windows 10/11 | `…-windows-x64-setup.exe` (instalador) ou `…-windows-x64-portable.zip` |
| macOS com chip Apple (M1 ou mais novo) | `…-macos-arm64.dmg` |
| macOS com processador Intel | `…-macos-intel.dmg` |
| Linux | `…-linux.tar.gz` (extraia e rode `./install.sh`) |

Os apps não têm assinatura digital paga:
- **Windows:** se aparecer "O Windows protegeu o computador", clique em *Mais informações* e depois em *Executar assim mesmo*.
- **macOS:** na primeira vez, clique no app com o botão direito e escolha *Abrir*. Depois, permita o Thonkytype em *Ajustes do Sistema › Privacidade e Segurança › Monitoramento de Entrada*.

O passo a passo completo está no [README](https://github.com/Lobbyboya/thonkytype#readme).
