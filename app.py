from flask import Flask, request, jsonify
from flask_cors import CORS
import pulp

app = Flask(__name__)
CORS(app)

def solve_problem(routes, epsilon_temps, epsilon_satisfaction):
    if not routes:
        return {"status": "No routes provided"}

    # Vérifier les clés
    for r in routes:
        if any(k not in r for k in ["cout", "temps", "satisfaction"]):
            return {"status": "Invalid route format"}

    model = pulp.LpProblem("PMO", pulp.LpMinimize)
    x = pulp.LpVariable.dicts("route", range(len(routes)), cat="Binary")

    # Objectif
    model += pulp.lpSum(routes[i]["cout"] * x[i] for i in range(len(routes)))

    # Contraintes
    model += pulp.lpSum(routes[i]["temps"] * x[i] for i in range(len(routes))) <= epsilon_temps
    model += pulp.lpSum(routes[i]["satisfaction"] * x[i] for i in range(len(routes))) >= epsilon_satisfaction
    model += pulp.lpSum(x[i] for i in range(len(routes))) == 1

    model.solve()

    if pulp.LpStatus[model.status] != "Optimal":
        return {"status": "No solution"}

    # Retourner la route sélectionnée
    for i in range(len(routes)):
        if x[i].value() == 1:
            return routes[i]


@app.route("/optimize", methods=["POST"])
def optimize():
    data = request.json
    return jsonify(solve_problem(
        data.get("routes", []),
        int(data.get("temps", 0)),
        int(data.get("satisfaction", 0))
    ))

@app.route("/simulate", methods=["POST"])
def simulate():
    data = request.json
    routes = data.get("routes", [])
    
    # Sécurité : Si pas de routes, on renvoie une liste vide immédiatement
    if not routes or len(routes) == 0:
        return jsonify([])

    try:
        all_temps = [float(r["temps"]) for r in routes]
        all_sat = [float(r["satisfaction"]) for r in routes]

        min_t, max_t = int(min(all_temps)), int(max(all_temps))
        min_s, max_s = int(min(all_sat)), int(max(all_sat))

        results = []
        seen_routes = set() # Utiliser un set est plus rapide qu'une liste

        for t in range(min_t, max_t + 1, 2):
            for s in range(min_s, max_s + 1, 5):
                # On appelle le solveur
                r = solve_problem(routes, t, s)
                
                if r and "status" not in r:
                    # Créer un identifiant unique pour éviter les doublons dans le Pareto
                    route_id = f"{r['cout']}-{r['temps']}-{r['satisfaction']}"
                    if route_id not in seen_routes:
                        results.append(r)
                        seen_routes.add(route_id)

        return jsonify(results)
    except Exception as e:
        print(f"Erreur simulation: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# OPTIONAL: Dans ta fonction solve_problem, ajoute msg=0 pour la vitesse
# model.solve(pulp.PULP_CBC_CMD(msg=0))


if __name__ == "__main__":
    app.run(debug=True)