#!/usr/bin/env python3
"""
Civ 6 Match History Data Cleaner

Parses messy copy-pasted match history data from CPLBot and outputs clean JSON.
"""

import re
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict


def parse_match_line(line):
    """Parse a match header line and extract match info."""
    # Match pattern: Match {id}; Gametype: {type}; Date: {date}
    pattern = r'Match (\d+); Gametype: ([^;]+); Date: (.+)$'
    match = re.match(pattern, line.strip())
    if match:
        return {
            'match_id': match.group(1),
            'gametype': match.group(2).strip(),
            'date_str': match.group(3).strip()
        }
    return None


def parse_player_line(line):
    """Parse a player result line and extract player info."""
    # Player pattern: position: [score] @player_name civilization [tags]
    # Examples:
    #  1: [ +32] @hedelåt kiviuq
    #  4: [  -6] @V Suleiman-Muhtesem
    #  6: [  -1] @DreamVoltage Canada [HOST]
    # 10: [ -29] @Ashu al_hasan

    pattern = r'^\s*(\d+):\s*\[\s*([+-]?\s*\d+)\]\s*@(.+)$'
    match = re.match(pattern, line)
    if not match:
        return None

    position = int(match.group(1))
    score_change = int(match.group(2).replace(' ', ''))
    rest = match.group(3).strip()

    # Extract tags like [HOST], [QUIT], [SUB], [SUBBED]
    tags = []
    tag_pattern = r'\[(HOST|QUIT|SUB|SUBBED)\]'
    found_tags = re.findall(tag_pattern, rest)
    tags = found_tags
    rest = re.sub(tag_pattern, '', rest).strip()

    # Now rest is "player_name civilization"
    # The civilization is the last word(s) - but player names can have spaces
    # Civilizations are typically single words or hyphenated (e.g., "Victoria age of steam", "Suleiman-Kanuni")

    # Known civilization patterns (we'll build this as we parse)
    # For now, let's split and assume the last "word" or known civ pattern is the civ

    parts = rest.split()
    if not parts:
        return None

    # Try to identify where the player name ends and civ begins
    # Common civs have specific patterns
    civ, player_name = extract_civ_and_player(rest)

    return {
        'position': position,
        'score_change': score_change,
        'player_name': player_name,
        'civilization': civ,
        'tags': tags
    }


def extract_civ_and_player(text):
    """
    Extract civilization and player name from text like "hedelåt kiviuq" or "DreamVoltage Canada"

    This is tricky because player names can have spaces and civs can have multiple words.
    We'll use a list of known civilizations.
    """
    # Known civilization names (comprehensive list for Civ 6)
    known_civs = {
        # Base civs and leaders
        'Abraham-Lincoln', 'ahiram', 'al_hasan', 'Australia', 'Aztec', 'Babylon',
        'Brazil', 'Byzantium', 'Canada', 'Catherine-BQ', 'Catherine-Magnificence',
        'Chandragupta', 'Cree', 'Egypt', 'Eleanor-En', 'Eleanor-Fr', 'ElizabethI',
        'England', 'Ethiopia', 'Gandhi', 'Gaul', 'Genghis-Khan', 'Georgia', 'Germany',
        'Gorgo', 'Gran-Colombia', 'Greece', 'Harald-Varangian', 'Hojo-Tokimune',
        'Hungary', 'Inca', 'Indonesia', 'Japan', 'Julius-Caesar', 'Khmer', 'kiviuq',
        'Korea', 'Kublai-China', 'Kublai-Mongolia', 'Ludwig', 'Macedon', 'Mali',
        'Maori', 'Mapuche', 'Maya', 'Mbande', 'Mvemba-a-Nzinga', 'Nader-Shah',
        'Netherlands', 'None', 'Norway', 'Nubia', 'olympias', 'Persia', 'Pericles',
        'Phoenicia', 'Poland', 'Portugal', 'Ptolemaic-Cleopatra', 'Qin-Mandate-of-Heaven',
        'Qin-Unifier', 'Ramses', 'Rome', 'Russia', 'Saladin-Sultan', 'Saladin-Vizier',
        'Scotland', 'Scythia', 'Sejong', 'Spain', 'spear_thrower', 'Suleiman-Kanuni',
        'Suleiman-Muhtesem', 'Sumeria', 'Sundiata-Keita', 'Sweden', 'Teddy-BM',
        'Teddy-RR', 'tekinich', 'Theodora', 'Tokugawa', 'trisong', 'vercingetorix',
        'Victoria', 'Victoria age of steam', 'Vietnam', 'Wu-Zetian', 'Yongle', 'Zulu'
    }

    text = text.strip()

    # First, try to match multi-word civs (like "Victoria age of steam")
    for civ in sorted(known_civs, key=len, reverse=True):
        if text.endswith(civ):
            player = text[:-len(civ)].strip()
            if player:
                return civ, player

    # If no known civ found, take the last word as civ
    parts = text.rsplit(maxsplit=1)
    if len(parts) == 2:
        return parts[1], parts[0]
    elif len(parts) == 1:
        # Just a single word - could be player or civ
        return parts[0], ''

    return '', text


def is_artifact_line(line):
    """Check if a line is an artifact (header junk, CPLBot markers, etc.)"""
    line = line.strip()

    # Empty lines
    if not line:
        return True

    # CPLBot markers
    if line in ['CPLBot', 'APP', 'sevdeawesome']:
        return True

    # Emoji line
    if line == '🙉':
        return True

    # Date/time line like " — 1/24/2026 8:49 PM"
    if line.startswith('—') or line.startswith('— '):
        return True

    return False


def parse_file(filepath):
    """Parse a single file and extract all matches."""
    matches = []
    current_match = None

    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            # Remove line number prefix if present (from read tool output)
            # Pattern like "     1→" at start of line
            line = re.sub(r'^\s*\d+→', '', line)

            line_stripped = line.strip()

            # Skip artifact lines
            if is_artifact_line(line_stripped):
                continue

            # Try to parse as match header
            match_info = parse_match_line(line_stripped)
            if match_info:
                # Save previous match if exists
                if current_match and current_match.get('players'):
                    matches.append(current_match)

                current_match = {
                    'match_id': match_info['match_id'],
                    'gametype': match_info['gametype'],
                    'date_str': match_info['date_str'],
                    'players': []
                }
                continue

            # Try to parse as player line
            if current_match is not None:
                player_info = parse_player_line(line_stripped)
                if player_info:
                    current_match['players'].append(player_info)

    # Don't forget the last match
    if current_match and current_match.get('players'):
        matches.append(current_match)

    return matches


def deduplicate_matches(all_matches):
    """Remove duplicate matches based on match_id."""
    seen_ids = set()
    unique_matches = []

    for match in all_matches:
        match_id = match['match_id']
        if match_id not in seen_ids:
            seen_ids.add(match_id)
            unique_matches.append(match)

    return unique_matches


def main():
    # Find all raw data files
    data_dir = Path(__file__).parent
    raw_data_dir = data_dir / 'raw_data'
    test_files = sorted(raw_data_dir.glob('*.txt'))

    print(f"Found {len(test_files)} data files:")
    for f in test_files:
        print(f"  - {f.name}")

    # Parse all files
    all_matches = []
    for filepath in test_files:
        print(f"\nParsing {filepath.name}...")
        matches = parse_file(filepath)
        print(f"  Found {len(matches)} matches")
        all_matches.extend(matches)

    print(f"\nTotal matches before deduplication: {len(all_matches)}")

    # Deduplicate
    unique_matches = deduplicate_matches(all_matches)
    print(f"Total matches after deduplication: {len(unique_matches)}")

    # Sort by match_id (which corresponds to time order)
    unique_matches.sort(key=lambda m: int(m['match_id']))

    # Calculate some statistics
    total_players = sum(len(m['players']) for m in unique_matches)
    civs_used = defaultdict(int)
    for match in unique_matches:
        for player in match['players']:
            civ = player['civilization']
            if civ and civ != 'None':
                civs_used[civ] += 1

    print(f"\nStatistics:")
    print(f"  Total player entries: {total_players}")
    print(f"  Unique civilizations used: {len(civs_used)}")

    # Gametypes breakdown
    gametypes = defaultdict(int)
    for match in unique_matches:
        gametypes[match['gametype']] += 1
    print(f"\n  Game types:")
    for gt, count in sorted(gametypes.items(), key=lambda x: -x[1]):
        print(f"    {gt}: {count} matches")

    # Top 10 most used civs
    print(f"\n  Top 10 most played civilizations:")
    for civ, count in sorted(civs_used.items(), key=lambda x: -x[1])[:10]:
        print(f"    {civ}: {count} plays")

    # Save to JSON
    output_file = data_dir / 'civ6_matches_clean.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'metadata': {
                'total_matches': len(unique_matches),
                'total_player_entries': total_players,
                'unique_civs': len(civs_used),
                'gametypes': dict(gametypes),
                'source_files': [f.name for f in test_files]
            },
            'matches': unique_matches
        }, f, indent=2, ensure_ascii=False)

    print(f"\nClean data saved to: {output_file}")

    # Also save a simplified CSV-like format for quick analysis
    csv_output = data_dir / 'civ6_results.csv'
    with open(csv_output, 'w', encoding='utf-8') as f:
        f.write('match_id,gametype,date,position,player,civilization,score_change,is_host,quit\n')
        for match in unique_matches:
            for player in match['players']:
                is_host = 'HOST' in player['tags']
                quit_game = 'QUIT' in player['tags']
                f.write(f"{match['match_id']},{match['gametype']},{match['date_str']},{player['position']},{player['player_name']},{player['civilization']},{player['score_change']},{is_host},{quit_game}\n")

    print(f"CSV data saved to: {csv_output}")


if __name__ == '__main__':
    main()
