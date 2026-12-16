Examples
========

This page contains examples of common ligmos usage patterns.

Broker Connection
-----------------

Basic ActiveMQ broker connection and subscription::

    from ligmos import utils

    # Default listener that prints all messages to STDOUT
    listener = utils.amq_listeners.ParrotSubscriber(dictify=False)

    # Connect to the broker and subscribe to topics
    conn = utils.amq.amqHelper('yourBrokerHostHere',
                               ['aTopic', 'anotherTopic'],
                               user=None,
                               passw=None,
                               port=61613,
                               connect=False,
                               listener=listener)
    conn.connect(listener=listener)

    # Publish a message
    conn.publish('aTopic', 'message body')

    # Disconnect
    conn.disconnect()

Configuration Parsing
---------------------

Parse configuration files into target objects::

    from ligmos.utils import confparsers, classes

    # Parse configuration
    config, common = confparsers.parseConfig(
        conffile='app.conf',
        confclass=classes.baseTarget,
        passfile='passwords.conf'
    )

    # Access parsed values
    for section_name, section_obj in config.items():
        print(f"Host: {section_obj.host}")
        print(f"Port: {section_obj.port}")

Worker Setup
------------

Setup a worker process with common patterns::

    from ligmos.workers import workerSetup
    from ligmos.utils import classes

    idict, cblk, args, runner = workerSetup.toServeMan(
        conffile='config.conf',
        passfile='passwords.conf',
        log='worker.log',
        conftype=classes.baseTarget
    )

Database Operations
-------------------

InfluxDB operations::

    from ligmos.utils import database

    # Create database connection
    db = database.influxobj(
        tablename='mydb',
        host='localhost',
        port=8086,
        user='writer',
        pw='password'
    )

    # Write data
    data = [{
        'measurement': 'mymeasurement',
        'time': '2024-01-01T00:00:00Z',
        'fields': {'value': 42}
    }]
    db.writeToDB(data)

SSH Operations
--------------

SSH connection and command execution::

    from ligmos.utils import ssh

    # Connect to remote host
    ssh_conn = ssh.SSHWrapper(
        host='remote.host.com',
        username='user',
        password='secret',
        connectOnInit=True
    )

    # Execute command
    status, stdout, stderr = ssh_conn.sendCommand('ls -la')

    # Close connection
    ssh_conn.closeConnection()
