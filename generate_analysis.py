#!/usr/bin/env python3
"""
Civ 6 Analysis - Generate Interactive HTML Report

Calculates win rates, play rates, and average positions for each civilization,
then generates an interactive HTML visualization.
"""

import json
from collections import defaultdict
from pathlib import Path

# Mapping from data civ names to image filenames
CIV_IMAGE_MAP = {
    'Abraham-Lincoln': 'America Abraham Lincoln.webp',
    'Australia': 'Australia John Curtin.webp',
    'Aztec': 'Aztec Montezuma.webp',
    'Babylon': 'Babylon Hammurabi.webp',
    'Brazil': 'Brazil Pedro II.webp',
    'Byzantium': 'Byzantium Basil II.webp',
    'Canada': 'Canada Wilfrid Laurier.webp',
    'Catherine-BQ': 'France Catherine de Medici (Black Queen).webp',
    'Catherine-Magnificence': 'France Catherine de Medici (Magnificence).webp',
    'Chandragupta': 'India Chandragupta.webp',
    'Cree': 'Cree Poundmaker.webp',
    'Egypt': 'Egypt Cleopatra (Egyptian).webp',
    'Eleanor-En': 'England Eleanor of Aquitaine (England).webp',
    'Eleanor-Fr': 'France Eleanor of Aquitaine (France).webp',
    'ElizabethI': 'England Elizabeth I.webp',
    'Ethiopia': 'Ethiopia Menelik II.webp',
    'Gandhi': 'India Gandhi.webp',
    'Gaul': 'Gaul Ambiorix.webp',
    'Genghis-Khan': 'Mongolia Genghis Khan.webp',
    'Georgia': 'Georgia Tamar.webp',
    'Germany': 'Germany Frederick Barbarossa.webp',
    'Gorgo': 'Greece Gorgo.webp',
    'Gran-Colombia': 'Gran Colombia Simón Bolívar.webp',
    'Harald-Varangian': 'Norway Harald Hardrada (Varangian).webp',
    'Hojo-Tokimune': 'Japan Hojo Tokimune.webp',
    'Hungary': 'Hungary Matthias Corvinus.webp',
    'Inca': 'Inca Pachacuti.webp',
    'Indonesia': 'Indonesia Gitarja.webp',
    'Julius-Caesar': 'Rome Julius Caesar.webp',
    'Khmer': 'Khmer Jayavarman VII.webp',
    'Korea': 'Korea Seondeok.webp',
    'Kublai-China': 'China Kublai Khan (China).webp',
    'Kublai-Mongolia': 'Mongolia Kublai Khan (Mongolia).webp',
    'Ludwig': 'Germany Ludwig II.webp',
    'Macedon': 'Macedon Alexander.webp',
    'Mali': 'Mali Mansa Musa.webp',
    'Maori': 'Maori Kupe.webp',  # May not exist
    'Mapuche': 'Mapuche Lautaro.webp',
    'Maya': 'Maya Lady Six Sky.webp',
    'Mbande': 'Kongo Nzinga Mbande.webp',
    'Mvemba-a-Nzinga': 'Kongo Mvemba a Nzinga.webp',
    'Nader-Shah': 'Persia Nader Shah.webp',
    'Netherlands': 'Netherlands Wilhelmina.webp',
    'Norway': 'Norway Harald Hardrada (Konge).webp',
    'Nubia': 'Nubia Amanitore.webp',
    'Pericles': 'Greece Pericles.webp',
    'Persia': 'Persia Cyrus.webp',
    'Phoenicia': 'Phoenicia Dido.webp',
    'Poland': 'Poland Jadwiga.webp',
    'Portugal': 'Portugal João III.webp',
    'Ptolemaic-Cleopatra': 'Egypt Cleopatra (Ptolemaic).webp',
    'Qin-Mandate-of-Heaven': 'China Qin (Mandate of Heaven).webp',
    'Qin-Unifier': 'China Qin (Unifier).webp',
    'Ramses': 'Egypt Ramses II.webp',
    'Rome': 'Rome Trajan.webp',
    'Russia': 'Russia Peter.webp',
    'Saladin-Sultan': 'Arabia Saladin (Sultan).webp',
    'Saladin-Vizier': 'Arabia Saladin (Vizier).webp',
    'Scotland': 'Scotland Robert the Bruce.webp',
    'Scythia': 'Scythia Tomyris.webp',
    'Sejong': 'Korea Sejong.webp',
    'Spain': 'Spain Philip II.webp',
    'Suleiman-Kanuni': 'Ottomans Suleiman (Kanuni).webp',
    'Suleiman-Muhtesem': 'Ottomans Suleiman (Muhteşem).webp',
    'Sumeria': 'Sumeria Gilgamesh.webp',
    'Sundiata-Keita': 'Mali Sundiata Keita.webp',
    'Sweden': 'Sweden Kristina.webp',
    'Teddy-BM': 'America Teddy Roosevelt (Bull Moose).webp',
    'Teddy-RR': 'America Teddy Roosevelt (Rough Rider).webp',
    'Theodora': 'Byzantium Theodora.webp',
    'Tokugawa': 'Japan Tokugawa.webp',
    'Victoria': 'England Victoria (Age of Empire).webp',
    'Victoria age of steam': 'England Victoria (Age of Steam).webp',
    'Vietnam': 'Vietnam Bà Triệu.webp',
    'Wu-Zetian': 'China Wu Zetian.webp',
    'Yongle': 'China Yongle.webp',
    'Zulu': 'Zulu Shaka.webp',
    # Lowercase variants (BBG mod civs)
    'ahiram': 'Phoenicia Ahiram.webp',
    'al_hasan': 'Swahili Al-Hasan ibn Sulaiman.webp',
    'kiviuq': 'Thule Kiviuq.webp',
    'olympias': 'Macedon Olympias.webp',
    'spear_thrower': 'Teotihuacán Spearthrower Owl.webp',
    'tekinich': 'Maya Te\' K\'inich II.webp',
    'trisong': 'Tibet Trisong Detsen.webp',
    'vercingetorix': 'Gaul Vercingetorix.webp',
}


def calculate_civ_stats(matches):
    """Calculate statistics for each civilization."""
    civ_stats = defaultdict(lambda: {
        'plays': 0,
        'wins': 0,
        'positions': [],
        'score_changes': []
    })

    for match in matches:
        players = match['players']
        num_players = len(players)

        for player in players:
            civ = player['civilization']
            if civ == 'None' or not civ:
                continue

            civ_stats[civ]['plays'] += 1
            civ_stats[civ]['positions'].append(player['position'])
            civ_stats[civ]['score_changes'].append(player['score_change'])

            # Win = position 1
            if player['position'] == 1:
                civ_stats[civ]['wins'] += 1

    # Calculate derived stats
    results = []
    all_positions = []

    for civ, stats in civ_stats.items():
        if stats['plays'] < 5:  # Minimum games threshold
            continue

        avg_position = sum(stats['positions']) / len(stats['positions'])
        all_positions.append(avg_position)

    # Calculate mean and std of avg positions for normalization
    if all_positions:
        mean_pos = sum(all_positions) / len(all_positions)
        variance = sum((p - mean_pos) ** 2 for p in all_positions) / len(all_positions)
        std_pos = variance ** 0.5
    else:
        mean_pos, std_pos = 5, 1

    for civ, stats in civ_stats.items():
        if stats['plays'] < 5:
            continue

        avg_position = sum(stats['positions']) / len(stats['positions'])
        win_rate = (stats['wins'] / stats['plays']) * 100
        avg_score = sum(stats['score_changes']) / len(stats['score_changes'])

        # Normalize position to standard deviations from mean
        pos_z_score = (avg_position - mean_pos) / std_pos if std_pos > 0 else 0

        results.append({
            'civ': civ,
            'plays': stats['plays'],
            'wins': stats['wins'],
            'win_rate': round(win_rate, 2),
            'avg_position': round(avg_position, 2),
            'pos_z_score': round(pos_z_score, 2),
            'avg_score': round(avg_score, 2),
            'image': CIV_IMAGE_MAP.get(civ, '')
        })

    return results, mean_pos, std_pos


def generate_html(civ_stats, mean_pos, std_pos, total_matches, total_players):
    """Generate the interactive HTML report."""

    # Sort by win rate for tables
    by_win_rate = sorted(civ_stats, key=lambda x: x['win_rate'], reverse=True)
    by_avg_pos = sorted(civ_stats, key=lambda x: x['avg_position'])
    by_plays = sorted(civ_stats, key=lambda x: x['plays'], reverse=True)

    civ_data_json = json.dumps(civ_stats)

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Civ 6 BBG Civilization Analysis</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #eee;
            min-height: 100vh;
            padding: 20px;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        h1 {{
            text-align: center;
            font-size: 2.5rem;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #f39c12, #e74c3c);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}

        .subtitle {{
            text-align: center;
            color: #888;
            margin-bottom: 30px;
        }}

        .stats-overview {{
            display: flex;
            justify-content: center;
            gap: 40px;
            margin-bottom: 40px;
            flex-wrap: wrap;
        }}

        .stat-box {{
            background: rgba(255,255,255,0.05);
            padding: 20px 40px;
            border-radius: 10px;
            text-align: center;
        }}

        .stat-box .value {{
            font-size: 2rem;
            font-weight: bold;
            color: #f39c12;
        }}

        .stat-box .label {{
            color: #888;
            font-size: 0.9rem;
        }}

        .chart-container {{
            background: rgba(255,255,255,0.03);
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 40px;
            position: relative;
        }}

        .chart-title {{
            font-size: 1.5rem;
            margin-bottom: 20px;
            color: #f39c12;
        }}

        #scatter-chart {{
            width: 100%;
            height: 600px;
            position: relative;
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 10px;
            overflow: hidden;
        }}

        .chart-point {{
            position: absolute;
            width: 12px;
            height: 12px;
            background: #333;
            border-radius: 50%;
            cursor: pointer;
            transition: transform 0.2s;
            z-index: 1;
        }}

        .chart-point:hover {{
            transform: scale(1.5);
            z-index: 100;
        }}

        .chart-point img {{
            position: absolute;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            top: -14px;
            left: -14px;
            opacity: 0;
            transition: opacity 0.2s;
            pointer-events: none;
            border: 2px solid #f39c12;
        }}

        .chart-point:hover img {{
            opacity: 1;
        }}

        .axis-label {{
            position: absolute;
            color: #888;
            font-size: 0.9rem;
        }}

        .x-axis-label {{
            bottom: -25px;
            left: 50%;
            transform: translateX(-50%);
        }}

        .y-axis-label {{
            left: -60px;
            top: 50%;
            transform: translateY(-50%) rotate(-90deg);
        }}

        .tooltip {{
            position: fixed;
            background: rgba(0,0,0,0.95);
            border: 1px solid #f39c12;
            border-radius: 10px;
            padding: 15px;
            pointer-events: none;
            z-index: 1000;
            display: none;
            min-width: 200px;
        }}

        .tooltip img {{
            width: 60px;
            height: 60px;
            border-radius: 50%;
            float: left;
            margin-right: 15px;
        }}

        .tooltip .civ-name {{
            font-size: 1.2rem;
            font-weight: bold;
            color: #f39c12;
        }}

        .tooltip .stat {{
            margin-top: 5px;
            font-size: 0.9rem;
        }}

        .tables-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 30px;
            margin-bottom: 40px;
        }}

        .table-section {{
            background: rgba(255,255,255,0.03);
            border-radius: 15px;
            padding: 20px;
        }}

        .table-section h3 {{
            color: #f39c12;
            margin-bottom: 15px;
            font-size: 1.2rem;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}

        th, td {{
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}

        th {{
            color: #888;
            font-weight: normal;
            font-size: 0.85rem;
        }}

        td {{
            font-size: 0.95rem;
        }}

        .civ-cell {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .civ-cell img {{
            width: 30px;
            height: 30px;
            border-radius: 50%;
        }}

        .good {{
            color: #2ecc71;
        }}

        .bad {{
            color: #e74c3c;
        }}

        .neutral {{
            color: #f39c12;
        }}

        .grid-lines {{
            position: absolute;
            width: 100%;
            height: 100%;
            pointer-events: none;
        }}

        .grid-line {{
            position: absolute;
            background: rgba(255,255,255,0.1);
        }}

        .grid-line.horizontal {{
            width: 100%;
            height: 1px;
        }}

        .grid-line.vertical {{
            width: 1px;
            height: 100%;
        }}

        .axis-tick {{
            position: absolute;
            color: #666;
            font-size: 0.75rem;
        }}

        .legend {{
            display: flex;
            justify-content: center;
            gap: 30px;
            margin-top: 20px;
            flex-wrap: wrap;
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            color: #888;
            font-size: 0.9rem;
        }}

        .search-container {{
            margin-bottom: 20px;
            text-align: center;
        }}

        #civ-search {{
            padding: 10px 20px;
            font-size: 1rem;
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 25px;
            background: rgba(255,255,255,0.05);
            color: #eee;
            width: 300px;
            outline: none;
        }}

        #civ-search:focus {{
            border-color: #f39c12;
        }}

        .highlight {{
            animation: pulse 0.5s ease-out;
        }}

        @keyframes pulse {{
            0% {{ transform: scale(1); }}
            50% {{ transform: scale(2); }}
            100% {{ transform: scale(1); }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Civ 6 BBG Civilization Analysis</h1>
        <p class="subtitle">Based on {total_matches:,} matches and {total_players:,} player entries</p>

        <div class="stats-overview">
            <div class="stat-box">
                <div class="value">{total_matches:,}</div>
                <div class="label">Total Matches</div>
            </div>
            <div class="stat-box">
                <div class="value">{len(civ_stats)}</div>
                <div class="label">Civilizations</div>
            </div>
            <div class="stat-box">
                <div class="value">{round(mean_pos, 1)}</div>
                <div class="label">Mean Position</div>
            </div>
        </div>

        <div class="chart-container">
            <h2 class="chart-title">Win Rate vs Average Position</h2>
            <p style="color: #888; margin-bottom: 15px;">Hover over points to see civilization details. Better civs appear in the top-left (high win rate, low position).</p>

            <div class="search-container">
                <input type="text" id="civ-search" placeholder="Search for a civilization...">
            </div>

            <div id="scatter-chart">
                <div class="grid-lines" id="grid-lines"></div>
            </div>

            <div class="legend">
                <div class="legend-item">
                    <span style="color: #2ecc71;">&#9650;</span> Top tier (high win rate, low avg position)
                </div>
                <div class="legend-item">
                    <span style="color: #e74c3c;">&#9660;</span> Bottom tier (low win rate, high avg position)
                </div>
            </div>
        </div>

        <div class="tables-container">
            <div class="table-section">
                <h3>Top 15 by Win Rate</h3>
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Civilization</th>
                            <th>Win Rate</th>
                            <th>Plays</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(f"""
                        <tr>
                            <td>{i+1}</td>
                            <td class="civ-cell">
                                <img src="images/{c['image']}" onerror="this.style.display='none'">
                                {c['civ']}
                            </td>
                            <td class="good">{c['win_rate']}%</td>
                            <td>{c['plays']}</td>
                        </tr>""" for i, c in enumerate(by_win_rate[:15]))}
                    </tbody>
                </table>
            </div>

            <div class="table-section">
                <h3>Bottom 15 by Win Rate</h3>
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Civilization</th>
                            <th>Win Rate</th>
                            <th>Plays</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(f"""
                        <tr>
                            <td>{i+1}</td>
                            <td class="civ-cell">
                                <img src="images/{c['image']}" onerror="this.style.display='none'">
                                {c['civ']}
                            </td>
                            <td class="bad">{c['win_rate']}%</td>
                            <td>{c['plays']}</td>
                        </tr>""" for i, c in enumerate(by_win_rate[-15:][::-1]))}
                    </tbody>
                </table>
            </div>

            <div class="table-section">
                <h3>Best Average Position</h3>
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Civilization</th>
                            <th>Avg Pos</th>
                            <th>Plays</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(f"""
                        <tr>
                            <td>{i+1}</td>
                            <td class="civ-cell">
                                <img src="images/{c['image']}" onerror="this.style.display='none'">
                                {c['civ']}
                            </td>
                            <td class="good">{c['avg_position']}</td>
                            <td>{c['plays']}</td>
                        </tr>""" for i, c in enumerate(by_avg_pos[:15]))}
                    </tbody>
                </table>
            </div>

            <div class="table-section">
                <h3>Most Played</h3>
                <table>
                    <thead>
                        <tr>
                            <th>#</th>
                            <th>Civilization</th>
                            <th>Plays</th>
                            <th>Win Rate</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(f"""
                        <tr>
                            <td>{i+1}</td>
                            <td class="civ-cell">
                                <img src="images/{c['image']}" onerror="this.style.display='none'">
                                {c['civ']}
                            </td>
                            <td class="neutral">{c['plays']}</td>
                            <td>{c['win_rate']}%</td>
                        </tr>""" for i, c in enumerate(by_plays[:15]))}
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <div class="tooltip" id="tooltip"></div>

    <script>
        const civData = {civ_data_json};
        const chart = document.getElementById('scatter-chart');
        const tooltip = document.getElementById('tooltip');
        const gridLines = document.getElementById('grid-lines');
        const search = document.getElementById('civ-search');

        // Chart dimensions (with padding)
        const padding = {{ top: 30, right: 30, bottom: 50, left: 60 }};

        // Calculate bounds
        const winRates = civData.map(c => c.win_rate);
        const avgPositions = civData.map(c => c.avg_position);

        const minWinRate = 0;
        const maxWinRate = Math.ceil(Math.max(...winRates) / 5) * 5;
        const minPos = Math.floor(Math.min(...avgPositions));
        const maxPos = Math.ceil(Math.max(...avgPositions));

        // Create grid lines and axis labels
        function createGrid() {{
            const chartRect = chart.getBoundingClientRect();
            const width = chartRect.width - padding.left - padding.right;
            const height = chartRect.height - padding.top - padding.bottom;

            // Horizontal grid lines (for win rate)
            for (let wr = 0; wr <= maxWinRate; wr += 5) {{
                const y = padding.top + height - (wr / maxWinRate) * height;

                const line = document.createElement('div');
                line.className = 'grid-line horizontal';
                line.style.top = y + 'px';
                line.style.left = padding.left + 'px';
                line.style.width = width + 'px';
                gridLines.appendChild(line);

                const tick = document.createElement('div');
                tick.className = 'axis-tick';
                tick.style.top = (y - 8) + 'px';
                tick.style.left = '5px';
                tick.textContent = wr + '%';
                gridLines.appendChild(tick);
            }}

            // Vertical grid lines (for avg position)
            for (let pos = minPos; pos <= maxPos; pos += 1) {{
                const x = padding.left + ((pos - minPos) / (maxPos - minPos)) * width;

                const line = document.createElement('div');
                line.className = 'grid-line vertical';
                line.style.left = x + 'px';
                line.style.top = padding.top + 'px';
                line.style.height = height + 'px';
                gridLines.appendChild(line);

                const tick = document.createElement('div');
                tick.className = 'axis-tick';
                tick.style.bottom = '10px';
                tick.style.left = (x - 10) + 'px';
                tick.textContent = pos;
                gridLines.appendChild(tick);
            }}

            // Axis labels
            const xLabel = document.createElement('div');
            xLabel.className = 'axis-tick';
            xLabel.style.bottom = '-5px';
            xLabel.style.left = (padding.left + width/2 - 50) + 'px';
            xLabel.textContent = 'Average Position (lower = better)';
            xLabel.style.fontSize = '0.85rem';
            gridLines.appendChild(xLabel);

            const yLabel = document.createElement('div');
            yLabel.className = 'axis-tick';
            yLabel.style.top = (padding.top + height/2) + 'px';
            yLabel.style.left = '-70px';
            yLabel.style.transform = 'rotate(-90deg)';
            yLabel.textContent = 'Win Rate % (higher = better)';
            yLabel.style.fontSize = '0.85rem';
            yLabel.style.whiteSpace = 'nowrap';
            gridLines.appendChild(yLabel);
        }}

        // Create data points
        function createPoints() {{
            const chartRect = chart.getBoundingClientRect();
            const width = chartRect.width - padding.left - padding.right;
            const height = chartRect.height - padding.top - padding.bottom;

            civData.forEach(civ => {{
                const x = padding.left + ((civ.avg_position - minPos) / (maxPos - minPos)) * width;
                const y = padding.top + height - (civ.win_rate / maxWinRate) * height;

                const point = document.createElement('div');
                point.className = 'chart-point';
                point.style.left = (x - 6) + 'px';
                point.style.top = (y - 6) + 'px';
                point.dataset.civ = civ.civ.toLowerCase();

                if (civ.image) {{
                    const img = document.createElement('img');
                    img.src = 'images/' + civ.image;
                    img.onerror = () => img.style.display = 'none';
                    point.appendChild(img);
                }}

                point.addEventListener('mouseenter', (e) => showTooltip(e, civ));
                point.addEventListener('mouseleave', hideTooltip);

                chart.appendChild(point);
            }});
        }}

        function showTooltip(e, civ) {{
            const imgHtml = civ.image
                ? `<img src="images/${{civ.image}}" onerror="this.style.display='none'">`
                : '';

            tooltip.innerHTML = `
                ${{imgHtml}}
                <div class="civ-name">${{civ.civ}}</div>
                <div class="stat">Win Rate: <strong>${{civ.win_rate}}%</strong></div>
                <div class="stat">Avg Position: <strong>${{civ.avg_position}}</strong></div>
                <div class="stat">Times Played: <strong>${{civ.plays}}</strong></div>
                <div class="stat">Total Wins: <strong>${{civ.wins}}</strong></div>
                <div class="stat">Avg Score Change: <strong>${{civ.avg_score > 0 ? '+' : ''}}${{civ.avg_score}}</strong></div>
            `;

            tooltip.style.display = 'block';

            const rect = tooltip.getBoundingClientRect();
            let left = e.clientX + 15;
            let top = e.clientY + 15;

            if (left + rect.width > window.innerWidth) {{
                left = e.clientX - rect.width - 15;
            }}
            if (top + rect.height > window.innerHeight) {{
                top = e.clientY - rect.height - 15;
            }}

            tooltip.style.left = left + 'px';
            tooltip.style.top = top + 'px';
        }}

        function hideTooltip() {{
            tooltip.style.display = 'none';
        }}

        // Search functionality
        search.addEventListener('input', (e) => {{
            const query = e.target.value.toLowerCase();
            const points = document.querySelectorAll('.chart-point');

            points.forEach(point => {{
                const civName = point.dataset.civ;
                if (query && civName.includes(query)) {{
                    point.style.background = '#f39c12';
                    point.style.transform = 'scale(1.5)';
                    point.style.zIndex = '100';
                }} else {{
                    point.style.background = '#333';
                    point.style.transform = 'scale(1)';
                    point.style.zIndex = '1';
                }}
            }});
        }});

        // Initialize
        createGrid();
        createPoints();

        // Handle resize
        window.addEventListener('resize', () => {{
            // Remove old points and grid
            document.querySelectorAll('.chart-point').forEach(p => p.remove());
            gridLines.innerHTML = '';
            createGrid();
            createPoints();
        }});
    </script>
</body>
</html>
'''

    return html


def main():
    data_dir = Path(__file__).parent

    # Load match data
    with open(data_dir / 'civ6_matches_clean.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    matches = data['matches']
    total_matches = len(matches)
    total_players = sum(len(m['players']) for m in matches)

    print(f"Loaded {total_matches} matches with {total_players} player entries")

    # Calculate statistics
    civ_stats, mean_pos, std_pos = calculate_civ_stats(matches)
    print(f"Calculated stats for {len(civ_stats)} civilizations")
    print(f"Mean position: {mean_pos:.2f}, Std: {std_pos:.2f}")

    # Generate HTML
    html = generate_html(civ_stats, mean_pos, std_pos, total_matches, total_players)

    output_file = data_dir / 'civ_analysis.html'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"\nGenerated: {output_file}")

    # Print top/bottom civs
    by_win_rate = sorted(civ_stats, key=lambda x: x['win_rate'], reverse=True)

    print("\n=== TOP 10 by Win Rate ===")
    for c in by_win_rate[:10]:
        print(f"  {c['civ']}: {c['win_rate']}% ({c['plays']} plays)")

    print("\n=== BOTTOM 10 by Win Rate ===")
    for c in by_win_rate[-10:][::-1]:
        print(f"  {c['civ']}: {c['win_rate']}% ({c['plays']} plays)")


if __name__ == '__main__':
    main()
