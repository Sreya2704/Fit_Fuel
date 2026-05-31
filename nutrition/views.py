from django.shortcuts import render

# Create your views here.
from rest_framework.generics import CreateAPIView,RetrieveAPIView,UpdateAPIView,ListAPIView,DestroyAPIView
from nutrition.serializers import UserSerializer,ProfileSerializer,FoodLogSerializer
from rest_framework import authentication,permissions
from nutrition.models import FoodLog,User
from nutrition.permissions import IsOwner,HasProfile
from nutrition.utility import analyze_food,generate_kerala_diet_plan

class UserCreateView(CreateAPIView):
    serializer_class=UserSerializer

class ProfileCreateView(CreateAPIView):
    serializer_class=ProfileSerializer
    authentication_classes=[authentication.TokenAuthentication]
    permission_classes=[permissions.IsAuthenticated]
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

from rest_framework.views import APIView
from rest_framework.response import Response

class ProfileDetailView(RetrieveAPIView,UpdateAPIView):
    serializer_class=ProfileSerializer
    authentication_classes=[authentication.TokenAuthentication]
    permission_classes=[permissions.IsAuthenticated,HasProfile]
    #qs or get_object
    #to run without getting id
    def get_object(self):
        return self.request.user.profile


    # def get(self,request,*args,**kwargs):
    # #   instance=Profile.object.get(request.user)
    #     profile_object=request.user.profile
    #     serializer_instance=ProfileSerializer(profile_object,many=False)
    #     return Response(data=serializer_instance.data)
    
from django.utils import timezone
from django.utils.dateparse import parse_date
from datetime import timedelta
class FoodLogListCreateView(ListAPIView,CreateAPIView):

    serializer_class=FoodLogSerializer
    #queryset=FoodLog.objects.all()
    authentication_classes=[authentication.TokenAuthentication]
    permission_classes=[permissions.IsAuthenticated,HasProfile]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    # def get(self,request,*args,**kwargs):
    #     qs=request.user.food_logs.all()
    #     serializer_instance=FoodLogSerializer(qs,many=True)
    #     return Response(data=serializer_instance.data)

    def get_queryset(self):
        current_date=timezone.now().date()
        qs=self.request.user.food_logs.filter(created_at__date=current_date)
        params=self.request.query_params

        if "start_date" in params and "end_date" in params:
            start_date=parse_date(params.get("start_date"))
            end_date=parse_date(params.get("end_date"))

            qs=self.request.user.food_logs.filter(created_at__date__gte= start_date,created_at__date__lte= end_date )

        if "filter_type" in params:
            filter_type=params.get("filter_type")
            if filter_type == "yesterday":
                yesterday=current_date - timedelta(days=1)
                qs=self.request.user.food_logs.filter(created_at__date = yesterday)

            if filter_type == "this_week":
                this_week=current_date-timedelta(days=7)
                qs=self.request.user.food_logs.filter(created_at__date = this_week)

        return qs
    
class FoodLogDetailView(RetrieveAPIView,UpdateAPIView,DestroyAPIView):
    serializer_class=FoodLogSerializer
    queryset=FoodLog.objects.all()
    authentication_classes=[authentication.TokenAuthentication]
    permission_classes=[IsOwner,HasProfile]
    # def get_object(self):
    #     return self.request.user.food_logs

class FoodScanView(APIView):
    authentication_classes=[authentication.TokenAuthentication]
    permission_classes=[permissions.IsAuthenticated,HasProfile]
    def post(self,request,*args,**kwargs):
        form_data=request.data
        image=form_data.get("image")
        try:
            data=analyze_food(image)

            qs=FoodLog.objects.create(
                title=data.get("food_name"),
                calories=data.get("average_calorie"),
                meal_type=data.get("meal_type","breakfast"),
                user=request.user
            )
            serializer_instance=FoodLogSerializer(qs)
            return Response(data=serializer_instance.data)
        except Exception as e:
            print(e)
            return Response(data={"message":"food scanning failed...."})


class DietPlanView(APIView):

    authentication_classes = [authentication.TokenAuthentication]

    permission_classes = [permissions.IsAuthenticated,HasProfile]

    def post(self, request, *args, **kwargs):

        user_profile = request.user.profile

        goal = request.data.get("goal")

        target_weight = request.data.get("target_weight")

        duration = request.data.get("duration")

        age = user_profile.age

        weight = user_profile.weight

        gender = user_profile.gender

        try:

            data = generate_kerala_diet_plan(goal=goal,
                age=age,
                weight=weight,
                gender=gender,
                target_weight=target_weight,
                duration=duration
            )

            return Response(data=data)

        except Exception as e:
            print(e)
            return Response(data={"message":"failed.."})
        
from django.db.models import Sum    

class SummaryView(APIView):
    authentication_classes = [authentication.TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated, HasProfile]

    def get(self, request, *args, **kwargs):
#   to get current date
        current_date = timezone.now().date()
#       to get users todays foodlog
        qs = request.user.food_logs.filter(created_at__date=current_date)
#       default per day calorie
        daily_calorie = request.user.profile.daily_calorie_goal
        params=self.request.query_params
        if "filter_type" in params:
            filter_type=params.get("filter_type")
            if filter_type == "yesterday":
                yesterday=current_date - timedelta(days=1)
                qs=self.request.user.food_logs.filter(created_at__date = yesterday)
            if filter_type == "this_week":
                this_week=current_date - timedelta(days=7)
                qs=self.request.user.food_logs.filter(created_at__date__gte = this_week)   
                daily_calorie_target=daily_calorie*7    
        if "start_date" in params and "end_date" in params:
            start_date=parse_date(params.get("start_date"))
            end_date=parse_date(params.get("end_date"))
            qs=self.request.user.food_logs.filter(created_at__date__gte= start_date,created_at__date__lte= end_date )        
        # in dict to get value using key 2 methods: get("key"),["key"]
        consumed_calories = qs.values("calories").aggregate(total=Sum("calories"))["total"] or 0
        #annotate : group and find the sum
        meal_type_summary=qs.values("meal_type").annotate(total=Sum("calories"))
        balance = daily_calorie - consumed_calories
        context={
                "daily_target":daily_calorie,
                "total_consumed_cal":consumed_calories,
                "remaining":balance,
                "meal_type_summary":meal_type_summary
            }
        return Response(data=context)


