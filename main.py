import asyncio
import requests
import builder

# import builtins, traceback

# node pokemon-showdown start --no-security

# _realPrint = builtins.print

# def _tracedPrint(*args, **kwargs):
#     frame = traceback.extract_stack()[-2]          # whoever called print
#     _realPrint(f"[{frame.filename}:{frame.lineno}]", *args, **kwargs)

# builtins.print = _tracedPrint

from poke_env.player import RandomPlayer
from poke_env.player import SimpleHeuristicsPlayer

import sampleTeams

class TeamReport:
    def __init__(self, team, type, wins=0, losses=0):
        self.team = team
        self.wins = wins
        self.losses = losses
        self.type = type

    @property
    def battles(self):
        return self.wins + self.losses

    @property
    def winRate(self):
        return self.wins / self.battles if self.battles else 0.0

    def __str__(self):
        lines = [
            " -------- Info About Current Team -------- ",
            f" Wins: {self.wins}",
            f" Losses: {self.losses}",
            f" Winrate: {self.winRate}",
            " Current Team:",
        ]
        for mon, setInfo in self.team:
            lines.append(f" {mon}\n    {setInfo[0]}")
        return "\n".join(lines)

async def main():

    generatedOUTeams = []

    for i in range(200):
        generatedOUTeams.append(TeamReport(team=builder.generateOUTeam(),type='Random'))

    generatedRandomTeams = []

    for i in range(0):
        generatedRandomTeams.append(TeamReport(team=builder.generateRandomLegalTeam(),type='Random'))

    # print("testing team:",generatedOUTeams[0].team)

    # print(builder.generatePokePaste(generatedOUTeams[0].team))

    givenTeam = TeamReport(team=sampleTeams.teams[0],type=builder.TeamType.SampleTeam)

    print(builder.generatePokePaste(sampleTeams.teams[0]))

    player_1 = SimpleHeuristicsPlayer(battle_format='gen9ou',team=builder.generatePokePaste(givenTeam.team))
    player_2 = SimpleHeuristicsPlayer(battle_format='gen9ou',team=builder.generatePokePaste(generatedOUTeams[0].team))

    for i in range(200):

        # player_1.update_team(builder.generatePokePaste(generatedOUTeams[i].team))
        player_2.update_team(builder.generatePokePaste(generatedOUTeams[i].team))

        await player_1.battle_against(player_2, n_battles=1)

        givenTeam.wins += player_1.n_won_battles
        givenTeam.losses += player_2.n_won_battles
        generatedOUTeams[i].losses += player_1.n_won_battles
        generatedOUTeams[i].wins += player_2.n_won_battles

        player_1.reset_battles()
        player_2.reset_battles()

    print(givenTeam)

    # print(f"Finished battles: {player_1.n_finished_battles}")
    # print(f"Player 1 wins: {player_1.n_won_battles}")
    # print(f"Player 2 wins: {player_2.n_won_battles}")

def makePopulation(size, ouFraction=0.5):
    amountOU = int(size * ouFraction)
    population = [TeamReport(builder.generateOUTeam(),type=builder.TeamType.OU) for i in range(amountOU)]
    population += [TeamReport(builder.generateRandomLegalTeam(),type=builder.TeamType.LegalTeam) for i in range(size - amountOU)]
    return population

if __name__ == "__main__":
    asyncio.run(main())