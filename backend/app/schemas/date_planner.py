from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class DatePlanRequest(BaseModel):
    conversation_id: str
    preferred_date: str = Field(min_length=3, max_length=80)
    time_range: str = Field(default="6:00 PM - 9:30 PM", min_length=3, max_length=60)
    person_a_area: str = Field(min_length=2, max_length=80)
    person_b_area: str = Field(min_length=2, max_length=80)
    budget_inr: int = Field(ge=250, le=50000)
    preferred_activities: List[str] = Field(default_factory=lambda: ["cafes", "culture"])
    food_preferences: List[str] = Field(default_factory=lambda: ["casual dining"])
    atmosphere: str = Field(default="casual and relaxed", min_length=2, max_length=80)
    travel_preference: str = Field(default="metro or short cab ride", min_length=2, max_length=80)
    modification_notes: Optional[str] = Field(default=None, max_length=400)


class ItineraryStop(BaseModel):
    order: int
    time_slot: str
    category: str
    venue_id: str
    venue_name: str
    address: str
    neighborhood: str
    maps_url: str
    opening_hours: str
    estimated_cost_inr: int
    travel_from_previous: str
    why_recommended: str
    verified_source: str
    photo_url: Optional[str] = None


class DateItinerary(BaseModel):
    title: str
    summary: str
    data_source: Literal["google_places", "openstreetmap", "demo_curated"]
    planner_mode: Literal["gemini", "openai", "demo_rule_based"]
    is_demo_mode: bool
    demo_notice: Optional[str] = None
    meeting_area: str
    person_a_travel: str
    person_b_travel: str
    total_estimated_cost_inr: int
    within_budget: bool
    booking_notice: str = (
        "No automatic bookings or payments are made in the MVP. Please double-check live hours before heading out."
    )
    stops: List[ItineraryStop] = Field(min_length=2, max_length=4)


class DatePlanVoteOut(BaseModel):
    user_id: str
    display_name: str
    decision: str
    note: Optional[str] = None
    updated_at: datetime


class DatePlanOut(BaseModel):
    id: str
    conversation_id: str
    proposed_by: str
    budget: int
    preferred_date: str
    preferences: dict
    itinerary: DateItinerary
    status: str
    version: int
    votes: List[DatePlanVoteOut]
    created_at: datetime
    updated_at: datetime


class DatePlanVoteRequest(BaseModel):
    decision: Literal["approved", "request_changes"]
    note: Optional[str] = Field(default=None, max_length=300)
