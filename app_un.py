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

#par cbc.exe
# @app.route("/simulate", methods=["POST"])
# def simulate():
#     data = request.json
#     routes = data.get("routes", [])
#     if not routes:
#         return jsonify([])

#     # 1. Trouver dynamiquement les bornes de temps et de satisfaction
#     all_temps = [r["temps"] for r in routes]
#     all_sat = [r["satisfaction"] for r in routes]

#     min_t, max_t = int(min(all_temps)), int(max(all_temps))
#     min_s, max_s = int(min(all_sat)), int(max(all_sat))

#     results = []
#     seen_routes = []

#     # 2. Boucler sur la plage réelle de tes données (+1 pour inclure le max)
#     for t in range(min_t, max_t + 1, 2):
#         for s in range(min_s, max_s + 1, 5):
#             r = solve_problem(routes, t, s)
            
#             # Vérifier si c'est une route valide et non un doublon
#             if r and "status" not in r:
#                 # Créer une clé unique pour comparer (cout-temps-sat)
#                 route_id = f"{r['cout']}-{r['temps']}-{r['satisfaction']}"
#                 if route_id not in seen_routes:
#                     results.append(r)
#                     seen_routes.append(route_id)

#     return jsonify(results)


#par simple brute-force
@app.route("/simulate", methods=["POST"])
def simulate():
    data = request.json
    routes = data.get("routes", [])
    if not routes:
        return jsonify([])

    # Algorithme ultra-rapide : On ne garde que les routes "efficaces"
    # Une route est efficace si aucune autre n'est à la fois moins chère, 
    # plus rapide ET plus satisfaisante.
    
    efficient_routes = []
    
    for r1 in routes:
        is_dominated = False
        for r2 in routes:
            # Si r2 est meilleur que r1 sur TOUS les points, on élimine r1
            if (r2['cout'] <= r1['cout'] and 
                r2['temps'] <= r1['temps'] and 
                r2['satisfaction'] >= r1['satisfaction'] and
                (r2['cout'] < r1['cout'] or r2['temps'] < r1['temps'] or r2['satisfaction'] > r1['satisfaction'])):
                is_dominated = True
                break
        
        if not is_dominated:
            # On évite les doublons exacts
            if r1 not in efficient_routes:
                efficient_routes.append(r1)

    return jsonify(efficient_routes)


if __name__ == "__main__":
    app.run(debug=True)