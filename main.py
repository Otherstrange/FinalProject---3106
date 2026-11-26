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

class TeamReport:
    def __init__(self, team, wins=0, losses=0):
        self.team = team
        self.wins = wins
        self.losses = losses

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

    for i in range(50):
        generatedOUTeams.append(TeamReport(team=builder.generateOUTeam()))

    generatedRandomTeams = []

    for i in range(20):
        generatedRandomTeams.append(TeamReport(team=builder.generateRandomLegalTeam()))

    # print("testing team:",generatedOUTeams[0].team)

    # print(builder.generatePokePaste(generatedOUTeams[0].team))

    player_1 = SimpleHeuristicsPlayer(battle_format='gen9ou',team=builder.generatePokePaste(generatedRandomTeams[0].team))
    player_2 = SimpleHeuristicsPlayer(battle_format='gen9ou',team=builder.generatePokePaste(generatedOUTeams[0].team))

    for i in range(50):

        # player_1.update_team(builder.generatePokePaste(generatedOUTeams[i].team))
        player_2.update_team(builder.generatePokePaste(generatedOUTeams[i].team))

        await player_1.battle_against(player_2, n_battles=1)

        generatedRandomTeams[0].wins += player_1.n_won_battles
        generatedRandomTeams[0].losses += player_2.n_won_battles
        generatedOUTeams[i].losses += player_1.n_won_battles
        generatedOUTeams[i].wins += player_2.n_won_battles

        player_1.reset_battles()
        player_2.reset_battles()

    print(generatedRandomTeams[0])

    # player_2.update_team

    # await player_1.battle_against(player_2, n_battles=1)

    # for battle_tag, battle in player_1.battles.items():
    #     print(f"Battle: {battle_tag}")

    # print("Your team:")
    # for pokemon in battle.team.values():
    #     print(pokemon.species, "item: ", pokemon.item)

    #     for i, move in enumerate(pokemon.moves.values()):

    #         if i == 0:
    #             print("     ", move.id, end=", ")

    #         elif i == len(pokemon.moves) - 1:
    #             print(move.id)

    #         else:
    #             print(move.id, end=", ")

    # print("\n-----------------------------------\nOpponent team:")
    # for pokemon in player_2.battles[battle_tag].team.values():
    #     print(pokemon.species, "item: ", pokemon.item)

    #     for i, move in enumerate(pokemon.moves.values()):

    #         if i == 0:
    #             print("     ", move.id, end=", ")

    #         elif i == len(pokemon.moves) - 1:
    #             print(move.id)
                
    #         else:
    #             print(move.id, end=", ")

    # print(f"Finished battles: {player_1.n_finished_battles}")
    # print(f"Player 1 wins: {player_1.n_won_battles}")
    # print(f"Player 2 wins: {player_2.n_won_battles}")


if __name__ == "__main__":
    asyncio.run(main())