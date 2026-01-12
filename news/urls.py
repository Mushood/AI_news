from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("rag-chat/", views.rag_chat, name="rag_chat"),
    path("api/rag-query/", views.rag_query_api, name="rag_query_api"),
    path("rag-chat-rerank/", views.rag_chat_rerank, name="rag_chat_rerank"),
    path("api/rag-query-rerank/", views.rag_query_api_rerank, name="rag_query_api_rerank"),
]