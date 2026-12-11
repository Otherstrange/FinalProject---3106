Genetic Algorithm Team Builder for Pokémon Showdown (Gen 9 OU)

A genetic algorithm that builds Gen 9 OU teams from premade sets provided by Smogon. Each team is scored by battling it against a fixed gauntlet of opponent teams on a local Pokémon Showdown server, with every team piloted by poke-env's SimpleHeuristicsPlayer.

Course project for 3106 (Fall 2026).

How it works
Representation. A team is six slots, each a Pokémon plus one set (item, ability, Tera type, nature, EVs, IVs, moves). Sets are taken as-is from Smogon's published sets, so every team is legal and every Pokémon has a complete build.
Pokémon pool. Smogon Gen 9 OU usage statistics (1825+ rating cutoff, October 2026); a Pokémon is eligible if its usage is above half of the OU cutoff and it has published sets. Roaring Moon is excluded, as it appears during this timeframe due to a suspect test.
Fitness. Win rate over a training gauntlet (generated OU-style and random legal teams).
Selection. Truncation selection: the top 20% of each generation survive and become the parents. Survivors are carried over unchanged (elitism) and re-scored every generation.
Crossover. Set-based: species shared by both parents are kept, and the remaining slots are filled from a random slice of each parent. Teams are keyed by base species so no team contains two formes of one species (Species Clause).
Mutation. With a set probability a Pokémon is replaced by a new one, and with another a Pokémon's set is switched.
Evaluation. The final teams are tested on a held-out gauntlet (freshly generated OU-style and random teams, plus 18 human-built sample teams never used in training) and compared with two new sets of baseline teams. Both baseline groups are put through one round of training to retrieve the top performers, then put through the same test gauntlet.
Concurrency. Several player pairs run battles at the same time against the local server (defined by NUMPAIRS in config.py).
Requirements
Python 3.10 or newer (developed and run on 3.15.1)
Node.js (to run Pokémon Showdown locally)
Python packages:
poke-env==0.16.1
requests==2.34.2

Install them with:

pip install -r requirements.txt

Setup
1. Install the Python packages (see above), ideally in a fresh environment.
2. Install Node.js (needed to run Pokémon Showdown) from https://nodejs.org, using the current LTS version, which also installs npm. Check that it works:
node --version
npm --version

Pokémon Showdown requires a reasonably recent Node.js; if npm install complains about the version, see the requirements in the Showdown repository's README.
3. Get Pokémon Showdown (not included in this repository):

git clone https://github.com/smogon/pokemon-showdown.git
cd pokemon-showdown
npm install
4. From the pokemon-showdown folder, in its own terminal, start the server and leave it running:
node pokemon-showdown start --no-security

--no-security lets the bots log in without accounts and removes rate limits. It is meant for local testing only.

Running

From this project's folder, with the server running:

python main.py

The program downloads the data files below on first use, builds the gauntlets and the starting population, trains for the configured number of generations, tests the results, and opens a text menu where you can browse each final team (its breakdown, and its PokePaste).

Settings

Run settings (population size, number of generations, battles per team for training and testing, number of concurrent player pairs, top-team fraction, mutation chances and so on) are defined in config.py. Edit that file before a run. For a quick demo, set the value of RUNTYPE to 'demo'. Otherwise, set it to None. 

Data sources

Most data is downloaded at run time, unless already cached, from:

Smogon usage statistics: https://www.smogon.com/stats/2026-10/chaos/gen9ou-1825.json
Showdown tier data: https://play.pokemonshowdown.com/data/formats-data.js
Showdown Pokédex: https://play.pokemonshowdown.com/data/pokedex.js
Smogon sets: https://play.pokemonshowdown.com/data/sets/gen9.json

The sample teams were converted to this project's format (sampleTeams.py) from the following source: https://www.smogon.com/forums/threads/sv-ou-sample-teams-new-samples-added-post-spl-and-tera-blast-ban.3712513/

The Showdown data files change when the game is updated. The data used for the reported results was retrieved in November 2026.

Credits and references
Pokémon Showdown: https://github.com/smogon/pokemon-showdown
poke-env: https://github.com/hsahovic/poke-env
Smogon University usage statistics, tier data and sample teams (see Data sources).
