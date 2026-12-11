import asyncio
import time
import random
import math
from poke_env.player import SimpleHeuristicsPlayer

# Other file imports
import builder
import sampleTeams
import config
from helperclasses import TeamGroup, TeamReport, StatTracker, BattleType

# node pokemon-showdown start --no-security

async def main():

    match config.RUNTYPE:

        case 'debug':
            config.BASEPOPULATIONNUM = 8
            config.NUMTRAININGBATTLES = 8
            config.NUMTESTINGBATTLES = 8
            config.MAXTRAINING = 1
            config.BOOLASKFORINPUT = False

        case 'demo':
            config.BASEPOPULATIONNUM = 20
            config.NUMTRAININGBATTLES = 32
            config.NUMTESTINGBATTLES = 64
            config.MAXTRAINING = 5
            config.BOOLASKFORINPUT = False


    # We generate our starting teams. makePopulation will split the generated team types evenly unless specified otherwise, so for now we get an even split
    trainTeamReportGroup = TeamGroup("Training Reports",makePopulation(config.BASEPOPULATIONNUM,seed=config.TEAMSEED,ouFraction=config.OUSPLIT))

    # Same for our opponents
    oppTrainReportGroup = TeamGroup("Opponent Reports",makePopulation(config.NUMTRAININGBATTLES,seed=config.TEAMSEED,ouFraction=config.OUSPLIT))

    # Next we will create our player agents. Battling is a little costly of time, so we run battles equal to the amount of pairs at a time.
    # To do this, we will generate players who will use the training teams, and opponents, in batches.
    trainingPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(config.NUMPAIRS)]
    opponentPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(config.NUMPAIRS)]

    start = time.perf_counter()

    print(f"{config.BLOCK} Initial Breakdown {config.BLOCK}")
    # and run a little visual report
    teamsBreakdown(trainTeamReportGroup, askForInput=config.BOOLASKFORINPUT)

    # We also update our statistics, as this will be generation 0
    stats = StatTracker("training stats")
    stats.postUpdate(trainTeamReportGroup.typeDistribution(), trainTeamReportGroup.statusMoveAmount())

    # await timingPairTest(trainTeamReports,opponentTeamReports,trainingPlayers,opponentPlayers,numBattles=numBattles,numPairs=numPairs, loopAmount=timingTest)

    # Okay now we start trainin! Queue training music!!!!
    for j in range(config.MAXTRAINING):

        # For each iteration, we start with some good ol' fashion battling, so we can collect data on who performed best
        await runTraining(trainTeamReportGroup,oppTrainReportGroup,trainingPlayers,opponentPlayers,numBattles=config.NUMTRAININGBATTLES,numPairs=config.NUMPAIRS)

        # Speaking of, once that is done, we grab the top 20% of performing teams. To do that first, we must order them
        bestPerformingTeams = sorted(trainTeamReportGroup.reports, key=lambda currTeamReport: currTeamReport.winRateTraining, reverse=True)

        # Now with them in a list, we keep only the top 20% 
        bestPerformingTeams = bestPerformingTeams[0:math.ceil(len(bestPerformingTeams)*config.TOPTEAMSVAL)]

        # If we are on the last loop, there is no more need for breeding, so we just take the top 20 and move on
        if j != config.MAXTRAINING - 1:

            # The parents stay fixed as the scored top 20%, and the new children collect in their own list
            parents = bestPerformingTeams
            children = []

            # Time for some good ol crossover, randomly picking parents from the top 20 to pair with each other til we have enough
            for i in range(config.BASEPOPULATIONNUM - len(parents)):

                randomParent1, randomParent2 = random.sample(parents, 2)

                # Yayyy now we crossover! Time for reproduction! 
                childTeam = builder.crossTeams(randomParent1.team,randomParent2.team)

                # We also roll the dice to see if we mutate the baby
                if random.random() < config.MONMUTATECHANCE:
                    builder.mutateTeam(childTeam, builder.TeamType.Random)

                # As well as a random set on that team
                if random.random() < config.MONMUTATECHANCE:
                    builder.mutateSet(childTeam)

                # Then we append that child to our children list!! First putting it in its own teamreport 
                childTeamReport = TeamReport(childTeam,builder.TeamType.ChildTeam)
                children.append(childTeamReport)

            # Determine the winrate of the top performing teams as defined by TOPTEAMSVAL
            localOverallMean = sum(report.winRateTraining for report in parents) / len(parents)

            # Record some pre-update stats
            stats.preUpdate((trainTeamReportGroup.winRateTraining,localOverallMean))

            # Reassign trainTeamReports to be of the new population (this runs once per generation, so it sits outside the child loop)
            trainTeamReportGroup.reports = parents + children

            print(f"{config.BLOCK} Iteration {j+1} Breakdown {config.BLOCK}")
            # and run a little visual report
            teamsBreakdown(trainTeamReportGroup, askForInput=config.BOOLASKFORINPUT)

            # Record some stats about the new gen
            stats.postUpdate(trainTeamReportGroup.typeDistribution(), trainTeamReportGroup.statusMoveAmount())

            # Before continuing, we reset the training stats for each team
            for team in trainTeamReportGroup.reports:
                team.resetTrainingStats()

        else:
            # In the case it is the last loop, we simply reassign the top 20 teams to our group for testing

            # Though we do need to determine the winrates
            localOverallMean = sum(report.winRateTraining for report in bestPerformingTeams) / len(bestPerformingTeams)

            # Record some pre-update stats
            stats.preUpdate((trainTeamReportGroup.winRateTraining,localOverallMean))

            trainTeamReportGroup.reports = bestPerformingTeams


    print(f"{config.BLOCK} TRAINING OVER, TIME TO TEST! {config.BLOCK}")

    print(f"{config.BLOCK} Training Breakdown {config.BLOCK}")
    # and run a little visual report
    teamsBreakdown(trainTeamReportGroup, askForInput=config.BOOLASKFORINPUT)

    # For testing, we will need a new batch of random teams, and ou teams. Additionally, we will bring in our sample teams from Smogon
    testRandomReports = TeamGroup("test",makePopulation(config.NUMTESTINGBATTLES,seed=config.TEAMSEED,ouFraction=0.0))
    testOUReports = TeamGroup("test",makePopulation(config.NUMTESTINGBATTLES,seed=config.TEAMSEED,ouFraction=1.0))
    testSampleReports = TeamGroup("test",[TeamReport(team=team, type=builder.TeamType.SampleTeam) for team in sampleTeams.teams])
    
    await runTesting(trainTeamReportGroup,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,config.NUMTESTINGBATTLES,config.NUMPAIRS)

    # Additionally, we need both random teams and OU teams to use as a baseline for comparison to the generated teams. Our helper function will help with that
    baselineOUTeamReports = await createBaselines(config.BASEPOPULATIONNUM,oppTrainReportGroup,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,config.NUMTESTINGBATTLES,config.NUMPAIRS,1)
    baselineOUTeamReports.name = "Baseline OU"
    baselineRandomTeamReports = await createBaselines(config.BASEPOPULATIONNUM,oppTrainReportGroup,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,config.NUMTESTINGBATTLES,config.NUMPAIRS,0)
    baselineRandomTeamReports.name = "Baseline Random"

    elapsedTime = time.perf_counter() - start
    print(f"{elapsedTime:.1f}s total for pairs {config.NUMPAIRS}")

    testBreakdown(trainTeamReportGroup, baselineOUTeamReports, baselineRandomTeamReports, stats, config.TEAMSEED)

async def runTraining(inTrainReportGroup, inOppReportGroup, trainPlayers, oppPlayers, numBattles, numPairs):

    for curTrainingTeamReport in inTrainReportGroup.reports:
        # Let's fire up the meat grinder and get to some training
        await runBattleSet(curTrainingTeamReport,inOppReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.train)

async def runTesting(inTrainReportGroup, inOppRandomReportGroup, inOppOUReportGroup, inSampleReportGroup, trainPlayers, oppPlayers, numTestBattles, numPairs):

    # It's time for our trained teams to perform against a gaunlet of testing teams
    for curTrainingTeamReport in inTrainReportGroup.reports:
        # Gaunlet time!!! This one is for randomly generated teams
        await runBattleSet(curTrainingTeamReport,inOppRandomReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.test)

        # Second Gaunlet time!!! This one is for the generated OU Teams
        await runBattleSet(curTrainingTeamReport,inOppOUReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.test)

        # Final gaunlet is against 18 sample teams provided by Smogon for Gen 9 OU. Let's see how they do...
        await runBattleSet(curTrainingTeamReport,inSampleReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.test)

# Function will run battles for one provided team report against the provided opponent reports.
async def runBattleSet(inTeamReport, inOppTeamReportGroup, players, oppPlayers, numPairs, type):

    # All pairs of training players will use the same team for each loop, so we set it here
    currTrainTeamPokePaste = builder.generatePokePaste(inTeamReport.team)

    # Well actually we set it here, the above just makes a PokePaste for the current training team
    for player in players:
        player.update_team(currTrainTeamPokePaste)

    # Then we run the battles, covering all teams provided in the inOppTeamReports
    for i in range(0, len(inOppTeamReportGroup.reports), numPairs):

        # We first gather the opponent teams for the current round, which are stored in the opponentTeams list
        roundTeamReports = inOppTeamReportGroup.reports[i:i + numPairs]

        # then we pair together each player, opponent, and the opponent's respective team for convenience
        matches = list(zip(players, oppPlayers, roundTeamReports))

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

            # Depending on the type of battle, either training or testing, we save the results to different places
            match type:

                # Training results are saved to the same variable
                case BattleType.train:

                    inTeamReport.winsTraining += player.n_won_battles
                    inTeamReport.lossesTraining += opponent.n_won_battles

                # Testing results are saved to their respective variables for analysis
                case BattleType.test:

                    # Since this is a general function, we must record the results to the proper location depending on what is specified
                    match opponentReport.type:

                        case builder.TeamType.Random:
                            inTeamReport.winRandom += player.n_won_battles
                            inTeamReport.lossRandom += opponent.n_won_battles

                        case builder.TeamType.OU:
                            inTeamReport.winOU += player.n_won_battles
                            inTeamReport.lossOU += opponent.n_won_battles

                        case builder.TeamType.SampleTeam:
                            inTeamReport.winSample += player.n_won_battles
                            inTeamReport.lossSample += opponent.n_won_battles

                        case _:
                            raise ValueError(f"Unknown team type: {opponentReport.type}")

            # We don't really need the stats on each player to be anything, so we reset them for the next loop
            player.reset_battles()
            opponent.reset_battles()

async def createBaselines(baselineSize, inTrainOppReportGroup, inOppRandomReportGroup, inOppOUReportGroup, inSampleReportGroup, basePlayers, oppPlayers, numTestBattles, numPairs, ouFrac, seed=None):

    # first we create the baseline reports, using the specified ou fraction.
    baselineTeamReportGroup = TeamGroup("baseline report",makePopulation(baselineSize,seed=seed,ouFraction=ouFrac))

    # Run them through one iteration of training
    await runTraining(baselineTeamReportGroup,inTrainOppReportGroup,basePlayers,oppPlayers,numBattles=config.NUMTRAININGBATTLES,numPairs=config.NUMPAIRS)

    # Then extract the top performing teams as defined by TOPTEAMSVAL
    bestPerformingTeams = sorted(baselineTeamReportGroup.reports, key=lambda currTeamReport: currTeamReport.winRateTraining, reverse=True)
    bestPerformingTeams = bestPerformingTeams[0:math.ceil(len(bestPerformingTeams)*config.TOPTEAMSVAL)]

    # Reassign to baselineTeamReportGroup
    baselineTeamReportGroup.reports = bestPerformingTeams

    # Then run them through testing
    await runTesting(baselineTeamReportGroup,inOppRandomReportGroup,inOppOUReportGroup,inSampleReportGroup,basePlayers,oppPlayers,numTestBattles,numPairs)

    # Finally, return the object
    return baselineTeamReportGroup

def teamsBreakdown(inTeamReportGroup, askForInput=False):
    print("---------------------------------------------------------------------------------------------------------")
    for team in inTeamReportGroup.reports:
        print(team)
        print("---------------------------------------------------------------------------------------------------------")
    if askForInput:
        input("Press enter to continue...")

def testBreakdown(inTeamReportGroup, baselineOUReportGroup, baselineRandomReportGroup, stats, seed=None):
    reports = inTeamReportGroup.reports

    # We will continually run this loop until the user requests it be broken
    while True:
        print("\n" * 60)
        print(f"{config.BLOCK} TEST REPORT (Seed Val: {seed}) {config.BLOCK}")
        print(inTeamReportGroup)
        print(baselineOUReportGroup)
        print(baselineRandomReportGroup)
        print()

        print(f" -------- Stats for the surviving trained teams -------- ")

        print(inTeamReportGroup.statusAmountString())
        print(inTeamReportGroup.typeChartString())
        print()

        print(f"{config.BLOCK} DISTRIBUTIONS {config.BLOCK}")
        print(stats.statusAmountString())
        print()
        print(stats.winMeanString())
        print()
        print(stats.typeChartString())

        print(f"{config.BLOCK} TRAINED TEAMS {config.BLOCK}")

        for i, report in enumerate(reports):
            print(f"{i}: {report.microBreakdownString()}")
        print()

        text = input(f"Enter a team id (0-{len(reports) - 1}) to view it, or q to quit: ").strip().lower()

        # Return if the user wants to exit
        if text == "q":
            return

        # Get mad at them for stupidity
        if not text.isdigit():
            input("Please enter a number or q. Press enter...")
            continue

        # Otherwise, they have provided a number, though possibly not one that corresponds to an id
        teamId = int(text)

        # Yell at them if they provide the wrong id
        if not 0 <= teamId < len(reports):
            input("No team with that id. Press enter...")
            continue

        specificTeamViewer(reports[teamId], teamId)

def specificTeamViewer(team, teamId):

    # We will continually run this loop until the user requests it be broken.
    while True:
        print("\n" * 60)
        print(team.testingString())
        print(team.teamString())
        print(team.statusAmountString())
        print(team.typeChartString())
        print()
        print(f"Team {teamId}:  [p] pokepaste   [b] back")
        choice = input("> ").strip().lower()

        if choice == "p":
            print("\n" * 60)
            print(builder.generatePokePaste(team.team))
            input("Press enter to go back...")

        elif choice == "b":
            return

        else:
            input("Unknown option. Press enter...")

def makePopulation(size, ouFraction=0.5, seed=None):

    # We set a seed before generation if we want to repeatedly check the same results. Setting the seed here affects the seed used by builder.py
    if seed is not None:
        random.seed(seed)
        
    amountOU = int(size * ouFraction)
    population = [TeamReport(builder.generateOUTeam(),type=builder.TeamType.OU) for i in range(amountOU)]
    population += [TeamReport(builder.generateRandomLegalTeam(),type=builder.TeamType.Random) for i in range(size - amountOU)]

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