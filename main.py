import asyncio
import time
import random
import builder
import math
import sampleTeams
from poke_env.player import RandomPlayer
from poke_env.player import SimpleHeuristicsPlayer

# node pokemon-showdown start --no-security

def winRateCalc(wins, losses):
    total = wins + losses
    return wins / total if total else 0.0

class TeamReport:
    def __init__(self, team, type,
                 winsTraining=0, lossesTraining=0,
                 winOU=0, lossOU=0,
                 winRandom=0, lossRandom=0,
                 winSample=0, lossSample=0):
        self.team = team
        self.type = type
        self.winsTraining = winsTraining
        self.lossesTraining = lossesTraining
        self.winOU = winOU
        self.lossOU = lossOU
        self.winRandom = winRandom
        self.lossRandom = lossRandom
        self.winSample = winSample
        self.lossSample = lossSample

    # ---------- training ----------
    @property
    def trainingBattles(self):
        return self.winsTraining + self.lossesTraining

    @property
    def winRateTraining(self):
        return winRateCalc(self.winsTraining, self.lossesTraining)

    # ---------- testing, per group ----------
    @property
    def battlesOU(self):
        return self.winOU + self.lossOU

    @property
    def battlesRandom(self):
        return self.winRandom + self.lossRandom

    @property
    def battlesSample(self):
        return self.winSample + self.lossSample

    @property
    def winRateOU(self):
        return winRateCalc(self.winOU, self.lossOU)

    @property
    def winRateRandom(self):
        return winRateCalc(self.winRandom, self.lossRandom)

    @property
    def winRateSample(self):
        return winRateCalc(self.winSample, self.lossSample)

    # ---------- testing, combined ----------
    @property
    def testingWins(self):
        return self.winOU + self.winRandom + self.winSample

    @property
    def testingLosses(self):
        return self.lossOU + self.lossRandom + self.lossSample

    @property
    def testingBattles(self):
        return self.testingWins + self.testingLosses

    @property
    def testingWinRate(self):
        return winRateCalc(self.testingWins, self.testingLosses)

    # ---------- actions (plain methods, called with parentheses) ----------
    def resetTrainingStats(self):
        self.winsTraining = 0
        self.lossesTraining = 0

    def resetTestingStats(self):
        self.winOU = self.lossOU = 0
        self.winRandom = self.lossRandom = 0
        self.winSample = self.lossSample = 0

    def printTrainingStats(self):
        print(self.__str__())

    def printTestingStats(self):
        print(self.testingString())

    # ---------- text ----------
    def teamString(self):
        return " | ".join(f"{mon} ({setInfo[0]})" for mon, setInfo in self.team)

    def testingString(self):
        return "\n".join([
            " -------- Testing Results -------- ",
            f"vs Sample: {self.winSample}-{self.lossSample} ({self.winRateSample:.2%})",
            f"vs OU-style: {self.winOU}-{self.lossOU} ({self.winRateOU:.2%})",
            f"vs Random: {self.winRandom}-{self.lossRandom} ({self.winRateRandom:.2%})",
            f"Overall: {self.testingWins}-{self.testingLosses} ({self.testingWinRate:.2%})",
        ])

    def __str__(self):
        return "\n".join([
            " -------- Info About Current Team -------- ",
            f"Training Wins: {self.winsTraining} | Training Losses: {self.lossesTraining} | Winrate: {self.winRateTraining:.2%}",
            " Current Team:",
            self.teamString(),
        ])

async def main():

    # Determines how many initial teams there are
    basePopulationNum = 30
    # Determines how many opponent teams are generated, and as a result, how many battles occur for each generated training team
    numTrainingBattles = 128
    # Determines how many opponents of each team type are generated for testing
    numTestingBattles = 256
    # Determines the max amount of training loops
    maxTraining = 30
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
    # Seed for repeated testing of the same teams
    teamSeed = 100
    # Split for generated OU teams and random teams
    ouSplit = 0.75
    # Variable that determines if input is asked at each breakdown
    boolAskForInput = False

    # We generate our starting teams. makePopulation will split the generated team types evenly unless specified otherwise, so for now we get an even split
    trainTeamReports = makePopulation(basePopulationNum,seed=teamSeed,ouFraction=ouSplit)

    # Same for our opponents
    opponentTeamReports = makePopulation(numTrainingBattles,seed=teamSeed,ouFraction=ouSplit)

    # Next we will create our player agents. Battling is a little costly of time, so we run battles equal to the amount of pairs at a time.
    # To do this, we will generate players who will use the training teams, and opponents, in batches.
    trainingPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(numPairs)]
    opponentPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(numPairs)]

    # start = time.perf_counter()

    print(f"\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C Initial Breakdown \u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C")
    # and run a little visual report
    teamsBreakdown(trainTeamReports, askForInput=boolAskForInput)

    # await timingPairTest(trainTeamReports,opponentTeamReports,trainingPlayers,opponentPlayers,numBattles=numBattles,numPairs=numPairs, loopAmount=timingTest)

    # Okay now we start trainin! Queue training music!!!!
    for j in range(maxTraining):

        # For each iteration, we start with some good ol' fashion battling, so we can collect data on who performed best
        await runTraining(trainTeamReports,opponentTeamReports,trainingPlayers,opponentPlayers,numBattles=numTrainingBattles,numPairs=numPairs)

        # Speaking of, once that is done, we grab the top 20% of performing teams. To do that first, we must order them
        bestPerformingTeams = sorted(trainTeamReports, key=lambda currTeamReport: currTeamReport.winRateTraining, reverse=True)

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

        print(f"\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C Iteration {j} Breakdown \u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C")
        # and run a little visual report
        teamsBreakdown(trainTeamReports, askForInput=boolAskForInput)

        # Before continuing, we reset the training stats for each team
        for team in trainTeamReports:
            team.resetTrainingStats()

    print("\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C TRAINING OVER, TIME TO TEST! \u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C")

    print(f"\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C Training Breakdown \u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C")
    # and run a little visual report
    teamsBreakdown(trainTeamReports, askForInput=boolAskForInput)

    # For training, we will need a new batch of random teams, and ou teams. Additionally, we will bring in our sample teams from Smogon
    testRandomReports = makePopulation(numTestingBattles,seed=teamSeed,ouFraction=0.0)
    testOUReports = makePopulation(numTestingBattles,seed=teamSeed,ouFraction=1.0)
    testSampleReports = [TeamReport(team=team, type=builder.TeamType.SampleTeam) for team in sampleTeams.teams]
    
    await runTesting(trainTeamReports,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,numTestingBattles,numPairs)

    print("\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C TEST REPORT \u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C")
    teamsTestBreakdown(trainTeamReports,boolAskForInput)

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
                curTrainingTeamReport.winsTraining += player.n_won_battles
                curTrainingTeamReport.lossesTraining += opponent.n_won_battles

                opponentReport.winsTraining += opponent.n_won_battles
                opponentReport.lossesTraining += player.n_won_battles

                # We don't really need the stats on each player to be anything, so we reset them for the next loop
                player.reset_battles()
                opponent.reset_battles()

async def runTesting(inTrainReports, inOppRandomReports, inOppOUReports, inSampleReports, trainPlayers, oppPlayers, numTestBattles, numPairs):

    # Now it's time for our trained teams to perform against a gaunlet of testing teams
    for curTrainingTeamReport in inTrainReports:

        # All pairs of training players will use the same team for each loop, so we set it here
        currTrainTeamPokePaste = builder.generatePokePaste(curTrainingTeamReport.team)

        # Well actually we set it here, the above just makes a PokePaste for the current training team
        for player in trainPlayers:
            player.update_team(currTrainTeamPokePaste)

        # Gaunlet time!!! This one is for randomly generated teams
        for i in range(0, numTestBattles, numPairs):

            # We first gather the opponent teams for the current round, which are stored in the opponentTeams list
            roundTeamReports = inOppRandomReports[i:i + numPairs]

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
                curTrainingTeamReport.winRandom += player.n_won_battles
                curTrainingTeamReport.lossRandom += opponent.n_won_battles

                opponentReport.winRandom += opponent.n_won_battles
                opponentReport.lossRandom += player.n_won_battles

                # We don't really need the stats on each player to be anything, so we reset them for the next loop
                player.reset_battles()
                opponent.reset_battles()

        # Second Gaunlet time!!! This one is for the generated OU Teams
        for i in range(0, numTestBattles, numPairs):

            # We first gather the opponent teams for the current round, which are stored in the opponentTeams list
            roundTeamReports = inOppOUReports[i:i + numPairs]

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
                curTrainingTeamReport.winOU += player.n_won_battles
                curTrainingTeamReport.lossOU += opponent.n_won_battles

                opponentReport.winOU += opponent.n_won_battles
                opponentReport.lossOU += player.n_won_battles

                # We don't really need the stats on each player to be anything, so we reset them for the next loop
                player.reset_battles()
                opponent.reset_battles()

        # Final gaunlet is against 18 sample teams provided by Smogon for Gen 9 OU. Let's see how they do...
        for i in range(0, len(inSampleReports), numPairs):

            # We first gather the opponent teams for the current round, which are stored in the opponentTeams list
            roundTeamReports = inSampleReports[i:i + numPairs]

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
                curTrainingTeamReport.winSample += player.n_won_battles
                curTrainingTeamReport.lossSample += opponent.n_won_battles

                opponentReport.winSample += opponent.n_won_battles
                opponentReport.lossSample += player.n_won_battles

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

def teamsTestBreakdown(inTeamReports, askForInput=False):
    print("---------------------------------------------------------------------------------------------------------")
    for team in inTeamReports:
        print("Pokemon on team:")
        print(team.teamString())
        team.printTestingStats()
        print("---------------------------------------------------------------------------------------------------------")
    if askForInput:
        input("Press enter to continue...")

def makePopulation(size, ouFraction=0.5, seed=None):

    # We set a seed before generation if we want to repeatedly check the same results. Setting the seed here affects the seed used by builder.py
    if seed is not None:
        random.seed(seed)
        
    amountOU = int(size * ouFraction)
    population = [TeamReport(builder.generateOUTeam(),type=builder.TeamType.OU) for i in range(amountOU)]
    population += [TeamReport(builder.generateRandomLegalTeam(),type=builder.TeamType.LegalTeam) for i in range(size - amountOU)]

    # then we set seed to None, just in case we did have a seed
    random.seed(None)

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