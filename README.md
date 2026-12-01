# Projeto 3 — execução e controles

O projeto tem duas aplicações independentes em Python/WebGPU. A primeira mostra a cena da mesa sobre um chão, com luz pontual e MSAA 4×. A segunda mostra a luminária Luxor, que pode girar a cabeça, saltar e produzir um reflexo borrado no piso.

## Preparação

É necessário ter Python, uma GPU com drivers compatíveis com WebGPU e as dependências de `requirements.txt`. No PowerShell, a partir da raiz do repositório:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Se o ambiente virtual já estiver criado, basta ativá-lo; não é preciso reinstalar as dependências a cada execução. Os dois programas devem ser iniciados a partir da pasta do repositório.

## Aplicação base

```powershell
python projeto_3_base.py
```

A janela abre com a mesa, uma caixa e duas esferas sobre o chão. A iluminação vem de uma luz pontual. O MSAA 4× já está ativo; não há tecla para ligá-lo ou desligá-lo. Para inspecionar os objetos de outros ângulos, arraste o mouse na janela: o arcball movimenta a câmera. Feche a janela para encerrar.

## Aplicação da luminária

```powershell
python projeto_3_adicionais.py
```

Clique na janela para garantir que ela receba as teclas. A luminária começa levantada. Aguarde o fim de cada movimento antes de dar o próximo comando.

| Tecla | Ação |
| --- | --- |
| `↓` | Abaixa a luminária. |
| `↑` | Levanta a luminária. |
| `←` | Salta para a frente, na direção escolhida pela cabeça. |
| `→` | Salta para trás, no sentido oposto. |
| `Shift` + `←` | Gira a cabeça 5° para um lado. |
| `Shift` + `→` | Gira a cabeça 5° para o outro lado. |
| `Q` | Fecha a janela. |

Para testar o salto, pressione `↓` e espere a luminária terminar de abaixar. Então use `←` para avançar ou `→` para recuar. Para verificar a mudança de direção, espere o fim do salto, gire a cabeça algumas vezes com `Shift` + `←` ou `Shift` + `→` e pressione uma das setas horizontais sem `Shift`. O corpo se alinha à direção escolhida antes de saltar. Após o pouso, é possível repetir o movimento; `↑` levanta a luminária quando ela estiver parada.

O reflexo borrado já aparece no chão e acompanha a animação. Assim como na aplicação base, arrastar o mouse movimenta a câmera por arcball. O programa final não possui tecla para alternar entre reflexo nítido e borrado; as imagens de comparação registram essas duas etapas do desenvolvimento.
