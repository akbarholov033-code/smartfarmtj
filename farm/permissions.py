from django.contrib.auth.decorators import login_required, permission_required


# Both decorators are kept here so all page permissions are defined in one place.
def can_view_farm(view):
    return login_required(permission_required('farm.view_farm', raise_exception=True)(view))


def can_add_farm(view):
    return login_required(permission_required('farm.add_farm', raise_exception=True)(view))


def can_change_farm(view):
    return login_required(permission_required('farm.change_farm', raise_exception=True)(view))


def can_delete_farm(view):
    return login_required(permission_required('farm.delete_farm', raise_exception=True)(view))


def can_view_schedule(view):
    return login_required(permission_required('farm.view_irrigationschedule', raise_exception=True)(view))


def can_add_schedule(view):
    return login_required(permission_required('farm.add_irrigationschedule', raise_exception=True)(view))


def can_change_schedule(view):
    return login_required(permission_required('farm.change_irrigationschedule', raise_exception=True)(view))


def can_delete_schedule(view):
    return login_required(permission_required('farm.delete_irrigationschedule', raise_exception=True)(view))
