BLOCK = "\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C"
ALLTYPES = ["Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting", "Poison", "Ground", "Flying", "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy"]
# Determines how many initial teams there are
BASEPOPULATIONNUM = 50
# Determines how many opponent teams are generated, and as a result, how many battles occur for each generated training team
NUMTRAININGBATTLES = 128
# Determines how many opponents of each team type are generated for testing
NUMTESTINGBATTLES = 256
# Determines the max amount of training loops
MAXTRAINING = 15
# Determines the amount of kept teams during each training iteration
TOPTEAMSVAL = 0.2
# Determines the odds of Pokemon mutation occurring, swapping one mon for another
MONMUTATECHANCE = 0.3
# Determines the odds of set mutation occurring, swapping the set of a given mon for a different set it has
SETMUTATECHANCE = 0.3
# Determines the amount of pairs of players and opponents
NUMPAIRS = 8
# Determines the amount of timing test runs
TIMINGTEST = 5
# Seed for repeated testing of the same teams. Set to None for no seed
TEAMSEED = None
# Split for generated OU teams and random teams
OUSPLIT = 0.75
# Variable that determines if input is asked at each breakdown
BOOLASKFORINPUT = False
# Two types of runs to specify: 'debug' for very short runs to test features, or 'demo' for the demonstration. Otherwise, leave at None
RUNTYPE = None