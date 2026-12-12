
import boto3
from datetime import datetime
from zoneinfo import ZoneInfo

# ==========================================
# 1. AWS EC2 CONNECTION
# ==========================================

ec2 = boto3.client("ec2")

TIMEZONE = ZoneInfo("Asia/Kolkata")


# ==========================================
# 2. USER-WISE EC2 SCHEDULES
# ==========================================

ALL_DAYS = [0, 1, 2, 3, 4, 5, 6]

USER_SCHEDULES = {

    "Dipraj": {
        "instance_id": "i-09e195ad3bb9db850",
        "instance_name": "server-1",
        "windows": [
            ("18:00", "02:00", ALL_DAYS)
        ]
    },

    "Sagar": {
        "instance_id": "i-0cd631b94a3e4d26c",
        "instance_name": "server-2",
        "windows": [
            ("06:00", "09:00", ALL_DAYS),
            ("22:00", "02:00", ALL_DAYS)
        ]
    },

    "Prachi": {
        "instance_id": "i-0948de01cc740864a",
        "instance_name": "server-3",
        "windows": [
            ("13:00", "17:00", ALL_DAYS),
            ("22:00", "01:00", ALL_DAYS)
        ]
    },

    "Manav": {
        "instance_id": "i-0838e9f6a1f059b9a",
        "instance_name": "sever-4",
        "windows": [
            ("09:00", "17:00", ALL_DAYS)
        ]
    }
}


# ==========================================
# 3. CHECK USER WORKING TIME
# ==========================================

def is_active(windows, now):

    current_time = now.time().replace(tzinfo=None)

    today = now.weekday()
    yesterday = (today - 1) % 7

    for start_str, stop_str, days in windows:

        start = datetime.strptime(
            start_str, "%H:%M"
        ).time()

        stop = datetime.strptime(
            stop_str, "%H:%M"
        ).time()

        # Normal schedule
        if start < stop:

            if today in days and start <= current_time < stop:
                return True

        # Overnight schedule
        else:

            if today in days and current_time >= start:
                return True

            if yesterday in days and current_time < stop:
                return True

    return False


# ==========================================
# 4. CHECK EC2 INSTANCE
# ==========================================

def get_instance(instance_id):

    response = ec2.describe_instances(
        InstanceIds=[instance_id],
        Filters=[
            {
                "Name": "tag:AutoSchedule",
                "Values": ["true"]
            }
        ]
    )

    for reservation in response["Reservations"]:

        for instance in reservation["Instances"]:

            return instance

    return None


# ==========================================
# 5. START OR STOP EC2
# ==========================================

def manage_instance(username, config, should_run):

    instance_id = config["instance_id"]
    instance_name = config["instance_name"]

    instance = get_instance(instance_id)

    if instance is None:

        print(f"{instance_name}: Instance not found or AutoSchedule tag missing")

        return "NOT FOUND"

    state = instance["State"]["Name"]

    # START EC2
    if should_run and state == "stopped":

        ec2.start_instances(
            InstanceIds=[instance_id]
        )

        action = "START REQUESTED"

    # STOP EC2
    elif not should_run and state == "running":

        ec2.stop_instances(
            InstanceIds=[instance_id]
        )

        action = "STOP REQUESTED"

    # ALREADY IN CORRECT STATE
    elif should_run and state == "running":

        action = "NO ACTION - ALREADY RUNNING"

    elif not should_run and state == "stopped":

        action = "NO ACTION - ALREADY STOPPED"

    else:

        action = f"WAITING - CURRENT STATE: {state}"

    print(
        f"User: {username} | "
        f"Instance: {instance_name} | "
        f"ID: {instance_id} | "
        f"State: {state} | "
        f"Should Run: {should_run} | "
        f"Action: {action}"
    )

    return action


# ==========================================
# 6. MAIN LAMBDA HANDLER
# ==========================================

def lambda_handler(event, context):

    now = datetime.now(TIMEZONE)

    print("====================================")
    print("AWS MULTI-USER EC2 SCHEDULER")
    print("====================================")

    print("Current IST:", now.strftime("%Y-%m-%d %H:%M:%S"))
    print("Current Day:", now.strftime("%A"))

    results = []

    # Process all four users
    for username, config in USER_SCHEDULES.items():

        should_run = is_active(
            config["windows"],
            now
        )

        print("\nChecking User:", username)
        print("Instance:", config["instance_name"])
        print("Should Run:", should_run)

        try:

            action = manage_instance(
                username,
                config,
                should_run
            )

            results.append({
                "user": username,
                "instance": config["instance_name"],
                "instance_id": config["instance_id"],
                "should_run": should_run,
                "action": action
            })

        except Exception as error:

            print(
                f"ERROR for {username}: {str(error)}"
            )

            results.append({
                "user": username,
                "instance": config["instance_name"],
                "action": "ERROR",
                "error": str(error)
            })

    print("\n====================================")
    print("SCHEDULER COMPLETED")
    print("====================================")

    return {
        "statusCode": 200,
        "time_ist": now.isoformat(),
        "results": results
    }
