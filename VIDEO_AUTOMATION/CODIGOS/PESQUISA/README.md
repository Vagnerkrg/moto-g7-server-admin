# Motor diário de pesquisa

## Regra operacional

- Fuso: `America/Sao_Paulo`
- Início diário: **06:00**
- Tentativas: 06:00, 06:15, 06:30 e 06:45
- Ao concluir com sucesso, não roda novamente naquele dia.
- O resultado vira um snapshot e alimenta a criação dos vídeos.

## Fluxo

Google Trends + TikTok Trends → normalização → ranking → Top 10 → Moto G seleciona → criação.

O código não executa pesquisa contínua durante a manhã. Ele captura um lote diário, preservando a consistência do ciclo.

## Integração TikTok

` tiktok_trends.py ` está isolado para receber a implementação da fonte TikTok Trends quando definirmos um método de coleta estável e autorizado. Não há scraping frágil ou automação de login neste módulo.
