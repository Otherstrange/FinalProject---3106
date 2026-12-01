import asyncio
import requests
import time
import random
import builder
import math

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

    # for team in sampleTeams.teams:

    #     sampleTeamsList.append(TeamReport(team=team,type=builder.TeamType.SampleTeam))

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

    @property
    def resetStats(self):
        self.wins = 0
        self.losses = 0

    def __str__(self):
        lines = [
            " -------- Info About Current Team -------- ",
            f"Wins: {self.wins} | Losses: {self.losses} | Winrate: {self.winRate:.2%}",
            " Current Team:",
        ]
        lines.append(" | ".join(
            f"{mon} ({setInfo[0]})" for mon, setInfo in self.team
        ))
        return "\n".join(lines)

async def main():

    # Determines how many initial teams there are
    basePopulationNum = 30
    # Determines how many opponent teams are generated, and as a result, how many battles occur for each generated training team
    numBattles = 256
    # Determines the max amount of training loops
    maxTraining = 1
    # Determines the amount of kept teams during each training iteration
    topTeamsVal = 0.2
    # Determines the odds of Pokemon mutation occurring, swapping one mon for another
    monMutateChance = 0.2
    # Determines the odds of set mutation occurring, swapping the set of a given mon for a different set it has
    setMutateChance = 0.2
    # Determines the amount of pairs of players and opponents
    numPairs = 8
    # Determines the amount of timing test runs
    timingTest = 5

    # We generate our starting teams. makePopulation will split the generated team types evenly unless specified otherwise, so for now we get an even split
    trainTeamReports = makePopulation(basePopulationNum)

    # Same for our opponents
    opponentTeamReports = makePopulation(numBattles)

    # Next we will create our player agents. Battling is a little costly of time, so we run battles equal to the amount of pairs at a time.
    # To do this, we will generate players who will use the training teams, and opponents, in batches.
    trainingPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(numPairs)]
    opponentPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(numPairs)]

    # start = time.perf_counter()

    print(f"-------------------------------- Initial Breakdown --------------------------------")
    # and run a little visual report
    teamsBreakdown(trainTeamReports, askForInput=False)

    # await timingPairTest(trainTeamReports,opponentTeamReports,trainingPlayers,opponentPlayers,numBattles=numBattles,numPairs=numPairs, loopAmount=timingTest)

    # Okay now we start trainin! Queue training music!!!!
    for j in range(maxTraining):

        # For each iteration, we start with some good ol' fashion battling, so we can collect data on who performed best
        await runTraining(trainTeamReports,opponentTeamReports,trainingPlayers,opponentPlayers,numBattles=numBattles,numPairs=numPairs)

        # Speaking of, once that is done, we grab the top 20% of performing teams. To do that first, we must order them
        bestPerformingTeams = sorted(trainTeamReports, key=lambda currTeamReport: currTeamReport.winRate, reverse=True)

        # Now with them in a list, we keep only the top 20% 
        bestPerformingTeams = bestPerformingTeams[0:math.ceil(len(bestPerformingTeams)*topTeamsVal)]

        # print(f"Size of original list: {len(trainTeamReports)}, size of 20%: {len(bestPerformingTeams)}")

        # Time for some good ol crossover, randomly picking parents from the top 20 to pair with each other til we have enough
        for i in range(basePopulationNum - len(bestPerformingTeams)):

            randomParent1, randomParent2 = random.sample(bestPerformingTeams, 2)

            # Yayyy now we crossover! Time for reproduction! 
            childTeam = builder.crossTeams(randomParent1.team,randomParent2.team)

            # We also roll the dice to see if we mutate the baby
            if random.random() < monMutateChance:
                builder.mutateTeam(childTeam, builder.TeamType.LegalTeam)

            # As well as a random set on that team
            if random.random() < setMutateChance:
                builder.mutateSet(childTeam)

            # Then we append that child to our bestPerformingTeams list!! First putting it in its own teamreport 
            childTeamReport = TeamReport(childTeam,builder.TeamType.ChildTeam)
            bestPerformingTeams.append(childTeamReport)

        # Reassign trainTeamReports to be of the new population
        trainTeamReports = bestPerformingTeams

        print(f"-------------------------------- Iteration {j} Breakdown --------------------------------")
        # and run a little visual report
        teamsBreakdown(trainTeamReports, askForInput=True)
        
        
    # elapsedTime = time.perf_counter() - start
    # print(f"{elapsedTime:.1f}s total for pairs {numPairs}")

async def runTraining(inTrainReports, inOppReports, trainPlayers, oppPlayers, numBattles, numPairs):

    for curTrainingTeamReport in inTrainReports:

        # All 8 training players will use the same team for each loop, so we set it here
        currTrainTeamPokePaste = builder.generatePokePaste(curTrainingTeamReport.team)

        # Well actually we set it here, the above just makes a PokePaste for the current training team
        for player in trainPlayers:
            player.update_team(currTrainTeamPokePaste)

        # Ok let's fire up the meat grinder and get to some training
        for i in range(0, numBattles, numPairs):

            # We first gather the 8 opponent teams for the current round, which are stored in the opponentTeams list
            roundTeamReports = inOppReports[i:i + numPairs]

            # then we pair together each player, opponent, and the opponent's respective team for convenience
            matches = list(zip(trainPlayers, oppPlayers, roundTeamReports))

            # Update each opponent's team
            for player, opponent, opponentReport in matches:
                opponent.update_team(builder.generatePokePaste(opponentReport.team))

            # Then finally send them off to fight
            await asyncio.gather(*(
                player.battle_against(opponent, n_battles=1)
                for player, opponent, opponentReport in matches
            ))

            # Once each fight is over, we record the results
            for player, opponent, opponentReport in matches:
                curTrainingTeamReport.wins += player.n_won_battles
                curTrainingTeamReport.losses += opponent.n_won_battles

                opponentReport.wins += opponent.n_won_battles
                opponentReport.losses += player.n_won_battles

                # We don't really need the stats on each player to be anything, so we reset them for the next loop
                player.reset_battles()
                opponent.reset_battles()

def teamsBreakdown(inTeamReports, askForInput=False):
    print("---------------------------------------------------------------------------------------------------------")
    for team in inTeamReports:
        print(team)
        print("---------------------------------------------------------------------------------------------------------")
    if askForInput:
        input("Press enter to continue...")

def makePopulation(size, ouFraction=0.5, seed=None):

    # We set a seed before generation if we want to repeatedly check the same results. Setting the seed here affects the seed used by builder.py
    # if seed is not None:
    #     print(f"setting seed as: {seed}")
    #     random.seed(seed)
        
    amountOU = int(size * ouFraction)
    population = [TeamReport(builder.generateOUTeam(),type=builder.TeamType.OU) for i in range(amountOU)]
    population += [TeamReport(builder.generateRandomLegalTeam(),type=builder.TeamType.LegalTeam) for i in range(size - amountOU)]

    # then we set seed to None, just in case we did have a seed
    # random.seed(None)

    return population

async def timingPairTest(inTrainReports, inOppReports, trainPlayers, oppPlayers, numBattles, numPairs, loopAmount):

    timingAmounts = []

    for i in range(loopAmount):

        timingStart = time.perf_counter()

        await runTraining(inTrainReports,inOppReports,trainPlayers,oppPlayers,numBattles=numBattles,numPairs=numPairs)

        elapsedTime = time.perf_counter() - timingStart

        timingAmounts.append(elapsedTime)

    average = sum(timingAmounts) / len(timingAmounts)

    print(f"{average:.1f}s average for pairs {numPairs}, loop amount: {loopAmount}")

if __name__ == "__main__":
    asyncio.run(main())