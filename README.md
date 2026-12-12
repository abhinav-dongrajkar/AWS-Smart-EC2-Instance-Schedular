# AWS Smart EC2 Scheduler

**Multi-user automated EC2 instance management using AWS Lambda, Amazon
EventBridge Scheduler, Python, and Boto3.**

## Project Overview

AWS Smart EC2 Scheduler automates the start and stop of multiple Amazon
EC2 instances according to individual users' working schedules.

A single AWS Lambda function checks the current time in the
`Asia/Kolkata` time zone, evaluates each user's configured working
windows, identifies the associated EC2 instance, and requests the
required start or stop operation. Amazon EventBridge Scheduler invokes
the Lambda function every five minutes.

The project currently manages four EC2 instances:

  User             EC2 instance   Working schedule (IST)
  ---------------- -------------- -----------------------------------------
  Dipraj           `server-1`     6:00 PM -- 2:00 AM
  Sagar / Saagar   `server-2`     6:00 AM -- 9:00 AM; 10:00 PM -- 2:00 AM
  Prachi           `server-3`     1:00 PM -- 5:00 PM; 10:00 PM -- 1:00 AM
  Manav            `server-4`     9:00 AM -- 5:00 PM

The schedules above are configured for Monday through Sunday. Confirm
the exact spelling of each username in both the Lambda configuration and
the EC2 `ScheduleUser` tag.

## Architecture

``` text
                 Amazon EventBridge Scheduler
                       Every 5 minutes
                              |
                              v
                    AWS Lambda (Python)
                         Boto3
                              |
                 Check current time (IST)
                 Evaluate user schedules
                              |
             +----------------+----------------+
             |                |                |
             v                v                v
          server-1         server-2         server-3
          Dipraj           Sagar            Prachi
                              |
                              v
                           server-4
                            Manav

          Lambda execution role authorizes EC2 API calls
```

## AWS Services and Technologies

  Service / Technology           Purpose
  ------------------------------ ----------------------------------------------------
  Amazon EC2                     Hosts the four virtual server instances.
  AWS Lambda                     Runs the scheduling and instance-management logic.
  Amazon EventBridge Scheduler   Invokes Lambda every five minutes.
  Python                         Implements the scheduling logic.
  Boto3                          Python SDK used to call EC2 APIs.
  AWS IAM                        Controls permissions for Lambda and EventBridge.

## EC2 Tag Configuration

Each managed EC2 instance must have the following tags:

  Tag key          Example value
  ---------------- ---------------
  `Name`           `server-1`
  `AutoSchedule`   `true`
  `ScheduleUser`   `Dipraj`

Use the corresponding instance name and username for each of the other
three servers.

**Important:** Tag values and the Lambda configuration must match
exactly. Check spelling and capitalization. The Lambda implementation in
this project identifies instances by configured instance IDs and checks
the `AutoSchedule=true` tag; update the IDs if an instance is replaced.

## Repository Structure

``` text
aws-smart-ec2-scheduler/
├── lambda_function.py
├── README.md
└── screenshots/
    ├── 01-EC2-Instances-Overview.png
    ├── 02-Server-1-Tags.png
    ├── 03-Server-2-Tags.png
    ├── 04-Server-3-Tags.png
    ├── 05-Server-4-Tags.png
    ├── 06-IAM-Lambda-Execution-Role.png
    ├── 07-IAM-EC2-Permissions-Policy.png
    ├── 08-Lambda-Code-and-User-Schedules.png
    ├── 09-Lambda-Test-Execution-Result.png
    ├── 10-Lambda-Invoke-Configuration.png
    ├── 11-EventBridge-Schedule-Overview.png
    ├── 12-EventBridge-Cron-Expression.png
    ├── 13-EventBridge-Scheduler-IAM-Role.png
    ├── 14-Architecture-Diagram.png
    └── 15-Final-EC2-Instance-States.png
```

Rename or adjust screenshot filenames to match the files actually
committed to the repository. Do not include CloudWatch screenshots if
CloudWatch is not part of the documented project scope.

## Implementation Steps

1.  **Create EC2 instances** -- Launch four EC2 instances in the
    required AWS Region.
2.  **Apply tags** -- Add `Name`, `AutoSchedule=true`, and
    `ScheduleUser` tags to each instance.
3.  **Create the Lambda execution role** -- Allow the Lambda function to
    describe, start, and stop the intended EC2 instances.
4.  **Create the Lambda function** -- Use a supported Python runtime and
    add the project code in `lambda_function.py`.
5.  **Configure the schedules** -- Define each user's working windows in
    the Python configuration using 24-hour time.
6.  **Deploy and test Lambda** -- Deploy the code and run a test with an
    empty JSON event: `{}`.
7.  **Create the EventBridge schedule** -- Configure a recurring
    schedule that invokes the Lambda function every five minutes.
8.  **Configure the target** -- Select the Lambda function and use `{}`
    as the constant JSON input.
9.  **Verify the result** -- Check the Lambda response and the EC2
    console to confirm the actual instance states.

## EventBridge Cron Expression

Use this expression for a recurring five-minute schedule:

``` text
cron(0/5 * * * ? *)
```

  Field          Value   Meaning
  -------------- ------- -------------------------------
  Minutes        `0/5`   Every five minutes
  Hours          `*`     Every hour
  Day of month   `*`     Every day of the month
  Month          `*`     Every month
  Day of week    `?`     No specific day-of-week value
  Year           `*`     Every year

Configure the schedule's time zone consistently with the project. The
Lambda code uses `Asia/Kolkata` for its working-time calculations.

## IAM Permissions

The Lambda execution role needs permissions for the EC2 API operations
used by the code:

-   `ec2:DescribeInstances`
-   `ec2:StartInstances`
-   `ec2:StopInstances`

It also needs permission to write Lambda execution logs if logging is
enabled. EventBridge Scheduler uses a separate execution role that
permits it to invoke the target Lambda function
(`lambda:InvokeFunction`).

For a real deployment, follow least-privilege practices and restrict
permissions to the resources and actions required wherever supported.

## Testing

1.  Open the Lambda function in the AWS Console.
2.  Create or select a test event containing `{}`.
3.  Run the test and inspect the returned result.
4.  Confirm that all four configured instances are found and that the
    action for each instance matches its schedule.
5.  Verify the actual EC2 instance state in the EC2 console.

Example expected behavior at **11:00 PM IST**:

  User             Expected state
  ---------------- ----------------
  Dipraj           Running
  Sagar / Saagar   Running
  Prachi           Running
  Manav            Stopped

This is an expected schedule-based example, not a claim that a live test
has passed. Record actual results only after checking the Lambda
response and EC2 console.

## Important Notes and Limitations

-   EventBridge invokes the function every five minutes, so actions may
    occur after a schedule boundary rather than at the exact minute.
-   EC2 state transitions take additional time.
-   Stopped EC2 instances can still incur charges for attached EBS
    volumes and other associated resources.
-   Public IPv4 addresses and other associated resources may have
    separate charges.
-   The schedules are stored in the Lambda code. Changing a schedule
    requires updating and redeploying the function.
-   If an instance is terminated and recreated, update its instance ID
    in the Lambda configuration.
-   The schedule is configured for all seven days. Change the day
    configuration if weekends should be treated differently.
-   Test with non-production instances first because the function sends
    real EC2 start and stop requests.

## Future Enhancements

-   Store user schedules in Amazon DynamoDB.
-   Create a web dashboard to manage schedules.
-   Add notifications for start and stop operations.
-   Add a manual override mechanism.
-   Improve resource-level IAM restrictions.

## Author

**Name:** Abhinav Dongrajkar\
**Project:** AWS Smart EC2 Scheduler\
**Focus:** AWS Cloud Automation, Serverless Computing, and Python

------------------------------------------------------------------------

*This README describes the project design and setup. Update the
screenshots, instance IDs, usernames, and test results to match the
final deployed AWS environment before publishing the repository.*
