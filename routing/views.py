from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .services import get_route, RoutingError
from .fuel_optimizer import calculate_fuel_plan


class RouteAPIView(APIView):

    def post(self, request):
        start = request.data.get("start")
        end = request.data.get("end")

        if not start or not end:
            return Response(
                {"error": "Both 'start' and 'end' fields are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            route = get_route(start, end)
        except RoutingError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        fuel = calculate_fuel_plan(route["distance"], route["geometry"])

        return Response({
            "start": start,
            "end": end,
            "distance_miles": round(route["distance"], 2),
            "route_polyline": route["geometry"],
            "total_fuel_cost_usd": fuel["total_cost"],
            "fuel_stops": fuel["fuel_stops"],
        })
