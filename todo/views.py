from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Task


def index(request):
    return render(request, "todo/index.html", {"tasks": Task.objects.order_by("id")})


@require_POST
def add(request):
    title = request.POST.get("title", "").strip()
    if title:
        Task.objects.create(title=title[:200])
    return redirect("index")


@require_POST
def toggle(request, task_id):
    task = get_object_or_404(Task, pk=task_id)
    task.done = not task.done
    task.save()
    return redirect("index")


@require_POST
def delete(request, task_id):
    get_object_or_404(Task, pk=task_id).delete()
    return redirect("index")
