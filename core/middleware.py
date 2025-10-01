from core.models import Notification


class NotificationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.unread_count = 0
        if request.user.is_authenticated:
            if 'unread_count' not in request.session:
                request.unread_count = Notification.objects.filter(
                    user=request.user,
                    is_read=False
                ).count()
                request.session['unread_count'] = request.unread_count
            else:
                request.unread_count = request.session['unread_count']
        return self.get_response(request)