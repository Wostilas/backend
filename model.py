import pulp

def solve_problem(routes, epsilon_temps, epsilon_satisfaction):

    model = pulp.LpProblem("PMO", pulp.LpMinimize)

    x = pulp.LpVariable.dicts("route", range(len(routes)), cat="Binary")

    model += pulp.lpSum(routes[i]["cout"] * x[i] for i in range(len(routes)))

    model += pulp.lpSum(routes[i]["temps"] * x[i] for i in range(len(routes))) <= epsilon_temps
    model += pulp.lpSum(routes[i]["satisfaction"] * x[i] for i in range(len(routes))) >= epsilon_satisfaction

    model += pulp.lpSum(x[i] for i in range(len(routes))) == 1

    model.solve()

    if pulp.LpStatus[model.status] != "Optimal":
        return {"status": "No solution"}

    for i in range(len(routes)):
        if x[i].value() == 1:
            return routes[i]