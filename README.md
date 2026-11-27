# Painel de Baterias

Um widget translúcido na área de trabalho do Windows que mostra, num lugar só, a bateria do
mouse, do teclado, do controle e do headset sem fio. Não precisa deixar aberto o programa de
cada marca.

- Mostra se cada aparelho está ligado, a % de bateria e quando está carregando.
- Avisa quando algum aparelho chega a 20% ("Coloque para carregar!"), também com uma
  notificação do Windows.
- Fica fixo na área de trabalho e continua visível mesmo quando você clica em "mostrar a área
  de trabalho".
- O cadeado no canto do painel trava ou destrava a posição. Destravado, é só arrastar.
- Abre junto com o Windows e é bem leve: em repouso usa menos de 0,3% de um núcleo do
  processador e uns 40 MB de memória.

## Aparelhos que ele reconhece

Cada marca informa a bateria de um jeito diferente, por isso o painel só conhece estes:

| Aparelho | Como ele lê |
|---|---|
| Headset **MCHOSE V9 Pro** (receptor 2.4 GHz) | pergunta a bateria pelo receptor USB |
| Teclado **AK992** (receptor Evision) | pergunta a bateria pelo receptor USB |
| Mouse **Attack Shark** (receptor 2.4 GHz) | escuta o aviso de bateria que o próprio mouse manda |
| Controle **GameSir Nova 2 Lite** | usa a biblioteca do programa GameSir Connect (precisa estar instalado) |

Aparelhos de outras marcas não aparecem. Um aparelho que não estiver conectado aparece como
"desligado".

O painel **só lê** a bateria. Ele nunca altera configuração e nunca mexe no firmware dos
aparelhos.

## Como instalar

1. Instale o **Python 3**, pelo [python.org](https://www.python.org/downloads/) ou pela
   Microsoft Store. Se usar o instalador do python.org, marque "Add Python to PATH".
2. Se você tiver o controle GameSir, deixe o **GameSir Connect** instalado. Não precisa
   deixar o programa aberto.
3. Baixe esta pasta: botão verde **Code → Download ZIP**. Extraia o zip num lugar fixo, por
   exemplo `Documentos\Painel de Baterias`. O Windows vai abrir o painel a partir dessa pasta.
4. Dê dois cliques em **`instalar.bat`**.

O painel aparece no canto superior direito da tela e passa a abrir sozinho quando o Windows
liga.

## Menu (botão direito no painel ou no ícone perto do relógio)

- **Atualizar agora**
- **Esconder / Mostrar painel**
- **Travar posição**
- **Sempre por cima**
- **Efeito vidro**
- **Abrir junto com o Windows**
- **Fechar**

## Como desinstalar

1. Clique com o botão direito no painel e desmarque **Abrir junto com o Windows**.
2. Clique em **Fechar**.
3. Apague a pasta.

## Arquivos

- `painel_baterias.pyw`: o programa principal.
- `aparelhos.py`: a leitura de cada aparelho.
- `janela.py` e `desenho.py`: o widget, o ícone na bandeja e o desenho do painel.
- `winhid.py`: acesso aos receptores USB pelo próprio Windows. Não usa nenhuma biblioteca de
  fora.
- `controle_gamesir/LeitorGameSir.cs`: o código do leitor do controle. O `instalar.bat`
  transforma esse código em programa usando o compilador que já vem no Windows.
- `diagnostico/`: scripts de teste usados durante o desenvolvimento.
