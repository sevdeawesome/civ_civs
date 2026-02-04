#!/usr/bin/env python3
"""
Civ 6 Analysis - Stratified by Player Rating

Calculates win rates, play rates, and average positions for each civilization,
stratified by player rating brackets (every 100 rating points).

Player ratings are calculated by:
1. Starting all players at 1000
2. Applying cumulative score changes chronologically
"""

import json
from collections import defaultdict
from datetime import datetime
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
    'Maori': 'Maori Kupe.webp',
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
    # BBG mod civs
    'ahiram': 'Phoenicia Ahiram.webp',
    'al_hasan': 'Swahili Al-Hasan ibn Sulaiman.webp',
    'kiviuq': 'Thule Kiviuq.webp',
    'olympias': 'Macedon Olympias.webp',
    'spear_thrower': 'Teotihuacán Spearthrower Owl.webp',
    'tekinich': 'Maya Te\' K\'inich II.webp',
    'trisong': 'Tibet Trisong Detsen.webp',
    'vercingetorix': 'Gaul Vercingetorix.webp',
}

BASE_RATING = 1000


def parse_date(date_str):
    """Parse the date string format."""
    try:
        # Format: "Friday 10 October 2025 - 19:38:03"
        return datetime.strptime(date_str, "%A %d %B %Y - %H:%M:%S")
    except ValueError:
        return datetime.min


def calculate_player_ratings(matches):
    """Calculate player ratings based on cumulative score changes."""
    # Sort matches chronologically
    sorted_matches = sorted(matches, key=lambda m: parse_date(m['date_str']))

    player_ratings = defaultdict(lambda: BASE_RATING)

    # Track rating at each match for each player
    match_ratings = []  # List of (match, player_ratings_at_match_start)

    for match in sorted_matches:
        # Store ratings BEFORE this match
        ratings_snapshot = {}
        for player in match['players']:
            name = player['player_name']
            ratings_snapshot[name] = player_ratings[name]

        match_ratings.append((match, ratings_snapshot))

        # Update ratings AFTER this match
        for player in match['players']:
            name = player['player_name']
            player_ratings[name] += player['score_change']

    return match_ratings, player_ratings


def get_rating_bracket(rating):
    """Get rating bracket (rounds down to nearest 100)."""
    bracket = (rating // 100) * 100
    return bracket


def calculate_stratified_stats(match_ratings, min_plays=3):
    """Calculate civ stats stratified by player rating brackets."""
    # Structure: {bracket: {civ: {plays, wins, positions, score_changes}}}
    stratified_stats = defaultdict(lambda: defaultdict(lambda: {
        'plays': 0,
        'wins': 0,
        'positions': [],
        'score_changes': []
    }))

    # Also track overall bracket stats
    bracket_totals = defaultdict(lambda: {'plays': 0, 'wins': 0})

    for match, ratings_snapshot in match_ratings:
        for player in match['players']:
            civ = player['civilization']
            if civ == 'None' or not civ:
                continue

            player_name = player['player_name']
            rating = ratings_snapshot.get(player_name, BASE_RATING)
            bracket = get_rating_bracket(rating)

            stratified_stats[bracket][civ]['plays'] += 1
            stratified_stats[bracket][civ]['positions'].append(player['position'])
            stratified_stats[bracket][civ]['score_changes'].append(player['score_change'])

            bracket_totals[bracket]['plays'] += 1

            if player['position'] == 1:
                stratified_stats[bracket][civ]['wins'] += 1
                bracket_totals[bracket]['wins'] += 1

    # Calculate derived stats per bracket
    results_by_bracket = {}

    for bracket in sorted(stratified_stats.keys()):
        bracket_results = []
        civ_stats = stratified_stats[bracket]

        # Calculate mean position for this bracket
        all_positions = []
        for civ, stats in civ_stats.items():
            if stats['plays'] >= min_plays:
                avg_pos = sum(stats['positions']) / len(stats['positions'])
                all_positions.append(avg_pos)

        if all_positions:
            mean_pos = sum(all_positions) / len(all_positions)
            variance = sum((p - mean_pos) ** 2 for p in all_positions) / len(all_positions)
            std_pos = variance ** 0.5 if variance > 0 else 1
        else:
            mean_pos, std_pos = 5, 1

        for civ, stats in civ_stats.items():
            if stats['plays'] < min_plays:
                continue

            avg_position = sum(stats['positions']) / len(stats['positions'])
            win_rate = (stats['wins'] / stats['plays']) * 100
            avg_score = sum(stats['score_changes']) / len(stats['score_changes'])
            pos_z_score = (avg_position - mean_pos) / std_pos if std_pos > 0 else 0

            bracket_results.append({
                'civ': civ,
                'plays': stats['plays'],
                'wins': stats['wins'],
                'win_rate': round(win_rate, 2),
                'avg_position': round(avg_position, 2),
                'pos_z_score': round(pos_z_score, 2),
                'avg_score': round(avg_score, 2),
                'image': CIV_IMAGE_MAP.get(civ, '')
            })

        if bracket_results:
            results_by_bracket[bracket] = {
                'civs': bracket_results,
                'total_plays': bracket_totals[bracket]['plays'],
                'total_wins': bracket_totals[bracket]['wins'],
                'mean_pos': round(mean_pos, 2),
                'std_pos': round(std_pos, 2)
            }

    return results_by_bracket


def generate_html(stratified_results, final_player_ratings, total_matches, total_players):
    """Generate the interactive HTML report with rating stratification."""

    # Get all brackets sorted
    brackets = sorted(stratified_results.keys())

    # Calculate overall stats for comparison
    all_civs = defaultdict(lambda: {'plays': 0, 'wins': 0})
    for bracket, data in stratified_results.items():
        for civ_data in data['civs']:
            all_civs[civ_data['civ']]['plays'] += civ_data['plays']
            all_civs[civ_data['civ']]['wins'] += civ_data['wins']

    # Rating distribution data
    rating_distribution = defaultdict(int)
    for name, rating in final_player_ratings.items():
        bracket = get_rating_bracket(rating)
        rating_distribution[bracket] += 1

    # Prepare data for JavaScript
    stratified_json = json.dumps(stratified_results)
    brackets_json = json.dumps(brackets)
    rating_dist_json = json.dumps(dict(rating_distribution))

    # Generate bracket selector options
    bracket_options = '\n'.join([
        f'<option value="{b}">{b}-{b+99} Rating ({stratified_results[b]["total_plays"]} games)</option>'
        for b in brackets
    ])

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Civ 6 BBG Analysis - By Player Rating</title>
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
            max-width: 1600px;
            margin: 0 auto;
        }}

        h1 {{
            text-align: center;
            font-size: 2.5rem;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #3498db, #9b59b6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}

        .subtitle {{
            text-align: center;
            color: #888;
            margin-bottom: 30px;
        }}

        .controls {{
            display: flex;
            justify-content: center;
            gap: 20px;
            margin-bottom: 30px;
            flex-wrap: wrap;
            align-items: center;
        }}

        .control-group {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .control-group label {{
            color: #888;
            font-size: 0.9rem;
        }}

        select, input[type="text"] {{
            padding: 10px 15px;
            font-size: 1rem;
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 8px;
            background: rgba(255,255,255,0.05);
            color: #eee;
            outline: none;
            cursor: pointer;
        }}

        select:hover, input[type="text"]:focus {{
            border-color: #3498db;
        }}

        .stats-overview {{
            display: flex;
            justify-content: center;
            gap: 30px;
            margin-bottom: 40px;
            flex-wrap: wrap;
        }}

        .stat-box {{
            background: rgba(255,255,255,0.05);
            padding: 15px 30px;
            border-radius: 10px;
            text-align: center;
            min-width: 120px;
        }}

        .stat-box .value {{
            font-size: 1.8rem;
            font-weight: bold;
            color: #3498db;
        }}

        .stat-box .label {{
            color: #888;
            font-size: 0.85rem;
        }}

        .chart-container {{
            background: rgba(255,255,255,0.03);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 30px;
        }}

        .chart-title {{
            font-size: 1.3rem;
            margin-bottom: 15px;
            color: #3498db;
        }}

        #scatter-chart {{
            width: 100%;
            height: 500px;
            position: relative;
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 10px;
            overflow: hidden;
        }}

        .chart-point {{
            position: absolute;
            cursor: pointer;
            transition: transform 0.2s;
            z-index: 1;
        }}

        .chart-point:hover {{
            transform: scale(1.4);
            z-index: 100;
        }}

        .chart-point img {{
            width: 100%;
            height: 100%;
            border-radius: 50%;
            border: 2px solid;
            box-sizing: border-box;
            object-fit: cover;
        }}

        .chart-point.no-image {{
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 8px;
            font-weight: bold;
            color: #fff;
            text-shadow: 0 0 2px rgba(0,0,0,0.8);
        }}

        .grid-lines {{
            position: absolute;
            width: 100%;
            height: 100%;
            pointer-events: none;
        }}

        .grid-line {{
            position: absolute;
            background: rgba(255,255,255,0.08);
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

        .tooltip {{
            position: fixed;
            background: rgba(0,0,0,0.95);
            border: 1px solid #3498db;
            border-radius: 10px;
            padding: 15px;
            pointer-events: none;
            z-index: 1000;
            display: none;
            min-width: 220px;
        }}

        .tooltip img {{
            width: 50px;
            height: 50px;
            border-radius: 50%;
            float: left;
            margin-right: 12px;
        }}

        .tooltip .civ-name {{
            font-size: 1.1rem;
            font-weight: bold;
            color: #3498db;
        }}

        .tooltip .stat {{
            margin-top: 4px;
            font-size: 0.85rem;
        }}

        .tables-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
            gap: 25px;
            margin-bottom: 40px;
        }}

        .table-section {{
            background: rgba(255,255,255,0.03);
            border-radius: 12px;
            padding: 18px;
        }}

        .table-section h3 {{
            color: #3498db;
            margin-bottom: 12px;
            font-size: 1.1rem;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}

        th, td {{
            padding: 8px 10px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.08);
        }}

        th {{
            color: #666;
            font-weight: normal;
            font-size: 0.8rem;
        }}

        td {{
            font-size: 0.9rem;
        }}

        .civ-cell {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .civ-cell img {{
            width: 26px;
            height: 26px;
            border-radius: 50%;
        }}

        .good {{ color: #2ecc71; }}
        .bad {{ color: #e74c3c; }}
        .neutral {{ color: #f39c12; }}

        .comparison-section {{
            background: rgba(255,255,255,0.03);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 30px;
        }}

        .comparison-title {{
            font-size: 1.3rem;
            margin-bottom: 20px;
            color: #9b59b6;
        }}

        .bracket-comparison {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }}

        .bracket-card {{
            background: rgba(255,255,255,0.05);
            border-radius: 10px;
            padding: 15px;
            cursor: pointer;
            transition: transform 0.2s, border-color 0.2s;
            border: 2px solid transparent;
        }}

        .bracket-card:hover {{
            transform: translateY(-3px);
        }}

        .bracket-card.selected {{
            border-color: #3498db;
        }}

        .bracket-card .bracket-label {{
            font-size: 1.1rem;
            font-weight: bold;
            color: #3498db;
        }}

        .bracket-card .bracket-stats {{
            font-size: 0.85rem;
            color: #888;
            margin-top: 5px;
        }}

        .search-highlight {{
            transform: scale(1.6) !important;
            z-index: 100 !important;
            filter: drop-shadow(0 0 8px #3498db) drop-shadow(0 0 15px #3498db);
        }}

        .search-highlight img {{
            border-color: #3498db !important;
            border-width: 3px !important;
        }}

        .legend {{
            display: flex;
            justify-content: center;
            gap: 25px;
            margin-top: 15px;
            flex-wrap: wrap;
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            color: #888;
            font-size: 0.85rem;
        }}

        .legend-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
        }}

        .civ-diff {{
            font-size: 0.75rem;
            padding: 2px 5px;
            border-radius: 4px;
            margin-left: 5px;
        }}

        .civ-diff.positive {{
            background: rgba(46, 204, 113, 0.2);
            color: #2ecc71;
        }}

        .civ-diff.negative {{
            background: rgba(231, 76, 60, 0.2);
            color: #e74c3c;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Civ 6 BBG Analysis - By Player Rating</h1>
        <p class="subtitle">Win rates and performance stratified by player skill level (every 100 rating points)</p>

        <div class="controls">
            <div class="control-group">
                <label>Rating Bracket:</label>
                <select id="bracket-select">
                    <option value="all">All Brackets Combined</option>
                    {bracket_options}
                </select>
            </div>
            <div class="control-group">
                <label>Search Civ:</label>
                <input type="text" id="civ-search" placeholder="Type to search...">
            </div>
        </div>

        <div class="stats-overview" id="stats-overview">
            <div class="stat-box">
                <div class="value" id="stat-matches">{total_matches:,}</div>
                <div class="label">Total Matches</div>
            </div>
            <div class="stat-box">
                <div class="value" id="stat-plays">-</div>
                <div class="label">Games in Bracket</div>
            </div>
            <div class="stat-box">
                <div class="value" id="stat-civs">-</div>
                <div class="label">Civs Played</div>
            </div>
            <div class="stat-box">
                <div class="value" id="stat-avg-wr">-</div>
                <div class="label">Expected Win Rate</div>
            </div>
        </div>

        <div class="comparison-section">
            <h2 class="comparison-title">Rating Brackets Overview</h2>
            <div class="bracket-comparison" id="bracket-cards"></div>
        </div>

        <div class="chart-container">
            <h2 class="chart-title">Win Rate vs Average Position</h2>
            <p style="color: #888; margin-bottom: 12px; font-size: 0.9rem;">
                Better civs appear in the top-left. Point size indicates play count. Hover for details.
            </p>
            <div id="scatter-chart">
                <div class="grid-lines" id="grid-lines"></div>
            </div>
            <div class="legend">
                <div class="legend-item">
                    <div class="legend-dot" style="background: #2ecc71;"></div>
                    Top tier (high win rate, low position)
                </div>
                <div class="legend-item">
                    <div class="legend-dot" style="background: #e74c3c;"></div>
                    Bottom tier (low win rate, high position)
                </div>
            </div>
        </div>

        <div class="tables-grid" id="tables-container"></div>
    </div>

    <div class="tooltip" id="tooltip"></div>

    <script>
        const stratifiedData = {stratified_json};
        const brackets = {brackets_json};
        const ratingDistribution = {rating_dist_json};

        const chart = document.getElementById('scatter-chart');
        const tooltip = document.getElementById('tooltip');
        const gridLines = document.getElementById('grid-lines');
        const search = document.getElementById('civ-search');
        const bracketSelect = document.getElementById('bracket-select');
        const tablesContainer = document.getElementById('tables-container');
        const bracketCards = document.getElementById('bracket-cards');

        const padding = {{ top: 30, right: 30, bottom: 50, left: 60 }};

        let currentBracket = 'all';
        let currentData = [];

        // Create bracket overview cards
        function createBracketCards() {{
            bracketCards.innerHTML = '';
            brackets.forEach(bracket => {{
                const data = stratifiedData[bracket];
                const card = document.createElement('div');
                card.className = 'bracket-card';
                card.dataset.bracket = bracket;

                const expectedWR = (data.total_wins / data.total_plays * 100).toFixed(1);

                card.innerHTML = `
                    <div class="bracket-label">${{bracket}}-${{bracket + 99}}</div>
                    <div class="bracket-stats">
                        ${{data.total_plays}} games · ${{data.civs.length}} civs
                        <br>Avg WR: ${{expectedWR}}%
                    </div>
                `;

                card.addEventListener('click', () => {{
                    bracketSelect.value = bracket;
                    updateDisplay();
                }});

                bracketCards.appendChild(card);
            }});
        }}

        // Get combined data for all brackets
        function getAllBracketsData() {{
            const combined = {{}};

            brackets.forEach(bracket => {{
                stratifiedData[bracket].civs.forEach(civ => {{
                    if (!combined[civ.civ]) {{
                        combined[civ.civ] = {{
                            civ: civ.civ,
                            plays: 0,
                            wins: 0,
                            positions: [],
                            scores: [],
                            image: civ.image
                        }};
                    }}
                    combined[civ.civ].plays += civ.plays;
                    combined[civ.civ].wins += civ.wins;
                    // Weighted average
                    for (let i = 0; i < civ.plays; i++) {{
                        combined[civ.civ].positions.push(civ.avg_position);
                        combined[civ.civ].scores.push(civ.avg_score);
                    }}
                }});
            }});

            return Object.values(combined).map(c => ({{
                civ: c.civ,
                plays: c.plays,
                wins: c.wins,
                win_rate: parseFloat((c.wins / c.plays * 100).toFixed(2)),
                avg_position: parseFloat((c.positions.reduce((a, b) => a + b, 0) / c.positions.length).toFixed(2)),
                avg_score: parseFloat((c.scores.reduce((a, b) => a + b, 0) / c.scores.length).toFixed(2)),
                image: c.image
            }})).filter(c => c.plays >= 5);
        }}

        function updateDisplay() {{
            currentBracket = bracketSelect.value;

            // Update bracket card highlighting
            document.querySelectorAll('.bracket-card').forEach(card => {{
                card.classList.toggle('selected', card.dataset.bracket === currentBracket);
            }});

            // Get data for selected bracket
            if (currentBracket === 'all') {{
                currentData = getAllBracketsData();
                const totalPlays = brackets.reduce((sum, b) => sum + stratifiedData[b].total_plays, 0);
                const totalWins = brackets.reduce((sum, b) => sum + stratifiedData[b].total_wins, 0);

                document.getElementById('stat-plays').textContent = totalPlays.toLocaleString();
                document.getElementById('stat-civs').textContent = currentData.length;
                document.getElementById('stat-avg-wr').textContent = (totalWins / totalPlays * 100).toFixed(1) + '%';
            }} else {{
                const bracketData = stratifiedData[currentBracket];
                currentData = bracketData.civs;

                document.getElementById('stat-plays').textContent = bracketData.total_plays.toLocaleString();
                document.getElementById('stat-civs').textContent = currentData.length;
                const expectedWR = (bracketData.total_wins / bracketData.total_plays * 100).toFixed(1);
                document.getElementById('stat-avg-wr').textContent = expectedWR + '%';
            }}

            // Redraw chart and tables
            redrawChart();
            createTables();
        }}

        function redrawChart() {{
            // Clear existing
            document.querySelectorAll('.chart-point').forEach(p => p.remove());
            gridLines.innerHTML = '';

            if (currentData.length === 0) return;

            createGrid();
            createPoints();
        }}

        function createGrid() {{
            const chartRect = chart.getBoundingClientRect();
            const width = chartRect.width - padding.left - padding.right;
            const height = chartRect.height - padding.top - padding.bottom;

            const winRates = currentData.map(c => c.win_rate);
            const avgPositions = currentData.map(c => c.avg_position);

            const maxWinRate = Math.ceil(Math.max(...winRates) / 5) * 5;
            const minPos = Math.floor(Math.min(...avgPositions));
            const maxPos = Math.ceil(Math.max(...avgPositions));

            // Store bounds for point creation
            chart.dataset.maxWr = maxWinRate;
            chart.dataset.minPos = minPos;
            chart.dataset.maxPos = maxPos;

            // Horizontal grid lines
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

            // Vertical grid lines
            for (let pos = minPos; pos <= maxPos; pos += 0.5) {{
                const x = padding.left + ((pos - minPos) / (maxPos - minPos)) * width;

                const line = document.createElement('div');
                line.className = 'grid-line vertical';
                line.style.left = x + 'px';
                line.style.top = padding.top + 'px';
                line.style.height = height + 'px';
                gridLines.appendChild(line);

                if (pos % 1 === 0) {{
                    const tick = document.createElement('div');
                    tick.className = 'axis-tick';
                    tick.style.bottom = '10px';
                    tick.style.left = (x - 10) + 'px';
                    tick.textContent = pos;
                    gridLines.appendChild(tick);
                }}
            }}

            // Axis labels
            const xLabel = document.createElement('div');
            xLabel.className = 'axis-tick';
            xLabel.style.bottom = '-5px';
            xLabel.style.left = (padding.left + width/2 - 60) + 'px';
            xLabel.textContent = 'Average Position (lower = better)';
            xLabel.style.fontSize = '0.8rem';
            gridLines.appendChild(xLabel);
        }}

        function createPoints() {{
            const chartRect = chart.getBoundingClientRect();
            const width = chartRect.width - padding.left - padding.right;
            const height = chartRect.height - padding.top - padding.bottom;

            const maxWinRate = parseFloat(chart.dataset.maxWr);
            const minPos = parseFloat(chart.dataset.minPos);
            const maxPos = parseFloat(chart.dataset.maxPos);

            const maxPlays = Math.max(...currentData.map(c => c.plays));

            currentData.forEach(civ => {{
                const x = padding.left + ((civ.avg_position - minPos) / (maxPos - minPos)) * width;
                const y = padding.top + height - (civ.win_rate / maxWinRate) * height;

                // Size based on plays (24-40px for face images)
                const size = 24 + (civ.plays / maxPlays) * 16;

                // Border color based on performance
                const performance = civ.win_rate / 10 - civ.avg_position / 2;
                let borderColor;
                if (performance > 0.5) borderColor = '#2ecc71';
                else if (performance < -0.5) borderColor = '#e74c3c';
                else borderColor = '#f39c12';

                const point = document.createElement('div');
                point.className = 'chart-point';
                point.style.left = (x - size/2) + 'px';
                point.style.top = (y - size/2) + 'px';
                point.style.width = size + 'px';
                point.style.height = size + 'px';
                point.dataset.civ = civ.civ.toLowerCase();

                if (civ.image) {{
                    const img = document.createElement('img');
                    img.src = 'images/' + civ.image;
                    img.style.borderColor = borderColor;
                    img.onerror = () => {{
                        // Fallback to colored circle with initials
                        point.classList.add('no-image');
                        point.style.background = borderColor;
                        point.textContent = civ.civ.substring(0, 2).toUpperCase();
                        img.remove();
                    }};
                    point.appendChild(img);
                }} else {{
                    // No image - show colored circle with initials
                    point.classList.add('no-image');
                    point.style.background = borderColor;
                    point.textContent = civ.civ.substring(0, 2).toUpperCase();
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
                <div class="stat">Avg Score: <strong>${{civ.avg_score > 0 ? '+' : ''}}${{civ.avg_score}}</strong></div>
            `;

            tooltip.style.display = 'block';

            const rect = tooltip.getBoundingClientRect();
            let left = e.clientX + 15;
            let top = e.clientY + 15;

            if (left + rect.width > window.innerWidth) left = e.clientX - rect.width - 15;
            if (top + rect.height > window.innerHeight) top = e.clientY - rect.height - 15;

            tooltip.style.left = left + 'px';
            tooltip.style.top = top + 'px';
        }}

        function hideTooltip() {{
            tooltip.style.display = 'none';
        }}

        function createTables() {{
            if (currentData.length === 0) {{
                tablesContainer.innerHTML = '<p style="color: #888; text-align: center;">No data for this bracket</p>';
                return;
            }}

            const byWinRate = [...currentData].sort((a, b) => b.win_rate - a.win_rate);
            const byAvgPos = [...currentData].sort((a, b) => a.avg_position - b.avg_position);
            const byPlays = [...currentData].sort((a, b) => b.plays - a.plays);

            const createTable = (title, data, mainCol, mainKey, mainClass) => {{
                const rows = data.slice(0, 12).map((c, i) => `
                    <tr>
                        <td>${{i + 1}}</td>
                        <td class="civ-cell">
                            <img src="images/${{c.image}}" onerror="this.style.display='none'">
                            ${{c.civ}}
                        </td>
                        <td class="${{mainClass}}">${{mainKey === 'win_rate' ? c[mainKey] + '%' : c[mainKey]}}</td>
                        <td>${{c.plays}}</td>
                    </tr>
                `).join('');

                return `
                    <div class="table-section">
                        <h3>${{title}}</h3>
                        <table>
                            <thead>
                                <tr>
                                    <th>#</th>
                                    <th>Civilization</th>
                                    <th>${{mainCol}}</th>
                                    <th>Plays</th>
                                </tr>
                            </thead>
                            <tbody>${{rows}}</tbody>
                        </table>
                    </div>
                `;
            }};

            tablesContainer.innerHTML =
                createTable('Top by Win Rate', byWinRate, 'Win Rate', 'win_rate', 'good') +
                createTable('Bottom by Win Rate', byWinRate.slice().reverse(), 'Win Rate', 'win_rate', 'bad') +
                createTable('Best Avg Position', byAvgPos, 'Avg Pos', 'avg_position', 'good') +
                createTable('Most Played', byPlays, 'Plays', 'plays', 'neutral');
        }}

        // Search functionality
        search.addEventListener('input', (e) => {{
            const query = e.target.value.toLowerCase();
            const points = document.querySelectorAll('.chart-point');

            points.forEach(point => {{
                const civName = point.dataset.civ;
                if (query && civName.includes(query)) {{
                    point.classList.add('search-highlight');
                }} else {{
                    point.classList.remove('search-highlight');
                }}
            }});
        }});

        // Bracket selection
        bracketSelect.addEventListener('change', updateDisplay);

        // Handle resize
        window.addEventListener('resize', redrawChart);

        // Initialize
        createBracketCards();
        updateDisplay();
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

    # Calculate player ratings chronologically
    print("Calculating player ratings...")
    match_ratings, final_player_ratings = calculate_player_ratings(matches)

    # Show rating distribution
    rating_dist = defaultdict(int)
    for name, rating in final_player_ratings.items():
        bracket = get_rating_bracket(rating)
        rating_dist[bracket] += 1

    print("\nPlayer rating distribution (final ratings):")
    for bracket in sorted(rating_dist.keys()):
        print(f"  {bracket}-{bracket+99}: {rating_dist[bracket]} players")

    # Calculate stratified statistics
    print("\nCalculating stratified civ stats...")
    stratified_results = calculate_stratified_stats(match_ratings, min_plays=3)

    print(f"Found {len(stratified_results)} rating brackets with sufficient data:")
    for bracket, data in sorted(stratified_results.items()):
        print(f"  {bracket}-{bracket+99}: {data['total_plays']} games, {len(data['civs'])} civs")

    # Generate HTML
    html = generate_html(stratified_results, final_player_ratings, total_matches, total_players)

    output_file = data_dir / 'civ_analysis_by_rating.html'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"\nGenerated: {output_file}")

    # Print some insights
    print("\n=== INSIGHTS BY RATING BRACKET ===")
    for bracket in sorted(stratified_results.keys())[:3]:  # Show first 3 brackets
        data = stratified_results[bracket]
        by_wr = sorted(data['civs'], key=lambda x: x['win_rate'], reverse=True)

        print(f"\n{bracket}-{bracket+99} Rating ({data['total_plays']} games):")
        print("  Top 3 civs:")
        for c in by_wr[:3]:
            print(f"    {c['civ']}: {c['win_rate']}% WR ({c['plays']} plays)")
        print("  Bottom 3 civs:")
        for c in by_wr[-3:]:
            print(f"    {c['civ']}: {c['win_rate']}% WR ({c['plays']} plays)")


if __name__ == '__main__':
    main()
